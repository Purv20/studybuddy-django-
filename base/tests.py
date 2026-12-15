import re

from .models import Message, Room, Topic

from django.contrib.auth.models import User
from django.core import mail
from django.test import TestCase
from django.urls import reverse


class PasswordResetFlowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='testuser@example.com',
            password='OldStrongPassword!123',
        )

    def test_login_page_has_forgot_password_link(self):
        response = self.client.get(reverse('login'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse('password_reset'))
        self.assertContains(response, 'Forgot password?')

    def test_password_reset_unknown_email_does_not_leak_account_existence(self):
        response = self.client.post(
            reverse('password_reset'),
            {'email': 'nonexistent@example.com'},
        )
        self.assertRedirects(response, reverse('password_reset_done'))
        self.assertEqual(len(mail.outbox), 0)

    def test_complete_password_reset_flow_and_token_validation(self):
        # 1. Request password reset
        response = self.client.post(
            reverse('password_reset'),
            {'email': self.user.email},
        )
        self.assertRedirects(response, reverse('password_reset_done'))
        self.assertEqual(len(mail.outbox), 1)

        # 2. Extract reset link from email
        email_body = mail.outbox[0].body
        match = re.search(r'https?://[^/]+(/reset/[^\s]+)', email_body)
        self.assertIsNotNone(match, f'Reset URL not found in email body:\n{email_body}')
        reset_path = match.group(1)

        # 3. Follow reset link (Django redirects to set-password session URL)
        response = self.client.get(reset_path, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['validlink'])
        set_password_url = response.request['PATH_INFO']

        # 4. Weak password fails Django password validation
        response = self.client.post(
            set_password_url,
            {'new_password1': '123', 'new_password2': '123'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context['form'].is_valid())

        # 5. Valid matching password succeeds
        new_password = 'NewStrongPassword!456'
        response = self.client.post(
            set_password_url,
            {'new_password1': new_password, 'new_password2': new_password},
        )
        self.assertRedirects(response, reverse('password_reset_complete'))

        complete_response = self.client.get(reverse('password_reset_complete'))
        self.assertEqual(complete_response.status_code, 200)
        self.assertContains(complete_response, reverse('login'))

        # 6. Old password fails, new password works
        self.assertFalse(
            self.client.login(username='testuser', password='OldStrongPassword!123')
        )
        self.assertTrue(
            self.client.login(username='testuser', password=new_password)
        )
        self.client.logout()

        # 7. Reusing the same reset token is rejected
        reuse_response = self.client.get(reset_path, follow=True)
        self.assertEqual(reuse_response.status_code, 200)
        self.assertFalse(reuse_response.context['validlink'])
        self.assertContains(reuse_response, 'Link invalid or expired')

    def test_invalid_token_is_handled(self):
        invalid_url = reverse(
            'password_reset_confirm',
            kwargs={'uidb64': 'invalid', 'token': 'invalid-token'},
        )
        response = self.client.get(invalid_url)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context['validlink'])
        self.assertContains(response, 'Link invalid or expired')


class HomepageRecentActivitiesTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='alice', password='Password!123')
        self.other_user = User.objects.create_user(username='bob', password='Password!123')
        self.outsider = User.objects.create_user(username='charlie', password='Password!123')

        self.topic_ml = Topic.objects.create(name='Machine learning')
        self.topic_web = Topic.objects.create(name='Web development')

        self.joined_room_a = Room.objects.create(
            host=self.other_user,
            topic=self.topic_ml,
            name='Neural networks',
            description='Deep learning study group',
        )
        self.joined_room_a.participants.add(self.user, self.other_user)

        self.joined_room_b = Room.objects.create(
            host=self.user,
            topic=self.topic_web,
            name='Frontend clinic',
            description='React & CSS',
        )
        self.joined_room_b.participants.add(self.user, self.other_user)

        self.unjoined_room = Room.objects.create(
            host=self.outsider,
            topic=self.topic_ml,
            name='Secret Lab',
            description='Not joined by alice',
        )
        self.unjoined_room.participants.add(self.outsider)

        self.msg_other_in_a = Message.objects.create(
            user=self.other_user,
            room=self.joined_room_a,
            body='Chain rule finally clicked!',
        )
        self.msg_self_in_b = Message.objects.create(
            user=self.user,
            room=self.joined_room_b,
            body='Splitting into smaller hooks helps.',
        )
        self.msg_outsider_in_unjoined = Message.objects.create(
            user=self.outsider,
            room=self.unjoined_room,
            body='This should NOT appear for alice.',
        )

    def test_anonymous_user_sees_no_recent_activities(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context['room_messages']), [])

    def test_authenticated_user_sees_joined_room_messages_newest_first(self):
        self.client.login(username='alice', password='Password!123')
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)

        activities = list(response.context['room_messages'])
        self.assertEqual(activities, [self.msg_self_in_b, self.msg_other_in_a])
        self.assertNotIn(self.msg_outsider_in_unjoined, activities)
        self.assertContains(response, 'Chain rule finally clicked!')
        self.assertContains(response, 'Splitting into smaller hooks helps.')
        self.assertNotContains(response, 'This should NOT appear for alice.')

    def test_user_with_no_joined_rooms_sees_empty_activities_gracefully(self):
        lonely = User.objects.create_user(username='lonely', password='Password!123')
        self.client.login(username='lonely', password='Password!123')
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context['room_messages']), [])


class CreateRoomModalTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='creator', password='Password!123')
        self.topic = Topic.objects.create(name='Mathematics')

    def test_create_room_requires_login(self):
        response = self.client.post(
            reverse('create-room'),
            {'name': 'Calc II', 'topic': 'Mathematics', 'description': 'Limits'},
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)

    def test_ajax_create_room_valid_submission(self):
        self.client.login(username='creator', password='Password!123')
        response = self.client.post(
            reverse('create-room'),
            {
                'name': 'Linear Algebra Lab',
                'topic': 'Mathematics',
                'description': 'Eigenvalues and eigenvectors',
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertIn('Linear Algebra Lab', data['card_html'])

        room = Room.objects.get(id=data['room_id'])
        self.assertEqual(room.host, self.user)
        self.assertEqual(room.topic, self.topic)
        self.assertEqual(room.description, 'Eigenvalues and eigenvectors')
        self.assertIn(self.user, room.participants.all())

    def test_ajax_create_room_validation_errors(self):
        self.client.login(username='creator', password='Password!123')
        response = self.client.post(
            reverse('create-room'),
            {'name': '', 'topic': '', 'description': 'Missing fields'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertFalse(data['success'])
        self.assertIn('name', data['errors'])
        self.assertIn('topic', data['errors'])
        self.assertEqual(Room.objects.count(), 0)


class RoomDetailTests(TestCase):
    def setUp(self):
        self.host = User.objects.create_user(username='hostuser', password='Password!123')
        self.member = User.objects.create_user(username='memberuser', password='Password!123')
        self.topic = Topic.objects.create(name='Physics')
        self.room = Room.objects.create(
            host=self.host,
            topic=self.topic,
            name='Quantum Mechanics Prep',
            description='Working through wavefunctions and operators.',
        )
        self.room.participants.add(self.host)

    def test_room_requires_login(self):
        response = self.client.get(reverse('room', args=[self.room.id]))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)

    def test_room_detail_renders_metadata_and_empty_state(self):
        self.client.login(username='memberuser', password='Password!123')
        response = self.client.get(reverse('room', args=[self.room.id]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Quantum Mechanics Prep')
        self.assertContains(response, 'Working through wavefunctions and operators.')
        self.assertContains(response, 'Physics')
        self.assertContains(response, 'No messages yet')
        self.assertNotContains(response, reverse('update-room', args=[self.room.id]))

    def test_host_sees_edit_and_delete_actions(self):
        self.client.login(username='hostuser', password='Password!123')
        response = self.client.get(reverse('room', args=[self.room.id]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse('update-room', args=[self.room.id]))
        self.assertContains(response, reverse('delete-room', args=[self.room.id]))

    def test_post_message_creates_message_and_adds_participant(self):
        self.client.login(username='memberuser', password='Password!123')
        response = self.client.post(
            reverse('room', args=[self.room.id]),
            {'body': 'Can someone explain bra-ket notation?'},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Can someone explain bra-ket notation?')
        self.assertIn(self.member, self.room.participants.all())

    def test_blank_message_is_ignored(self):
        self.client.login(username='memberuser', password='Password!123')
        self.client.post(reverse('room', args=[self.room.id]), {'body': '   '})
        self.assertEqual(self.room.message_set.count(), 0)


class UserProfileRedesignTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username='purvv',
            email='purv@example.com',
            password='Password!123',
        )
        self.owner.profile.name = 'Purv'
        self.owner.profile.bio = 'CS student'
        self.owner.profile.save()

        self.visitor = User.objects.create_user(
            username='visitor',
            password='Password!123',
        )
        self.topic = Topic.objects.create(name='C++')
        self.hosted_room = Room.objects.create(
            host=self.owner,
            topic=self.topic,
            name='DSA in C++',
            description='Graph traversals',
        )
        self.hosted_room.participants.add(self.owner)

        self.joined_room = Room.objects.create(
            host=self.visitor,
            topic=self.topic,
            name='Systems Programming',
            description='Memory and pointers',
        )
        self.joined_room.participants.add(self.visitor, self.owner)

        self.reply = Message.objects.create(
            user=self.owner,
            room=self.hosted_room,
            body='Dijkstra with a min-heap.',
        )

    def test_profile_displays_backend_user_data_hosted_and_joined_rooms(self):
        response = self.client.get(reverse('user-profile', args=[self.owner.id]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Purv')
        self.assertContains(response, '@purvv')
        self.assertContains(response, 'CS student')
        self.assertContains(response, 'DSA in C++')
        self.assertContains(response, 'Systems Programming')
        self.assertContains(response, 'Dijkstra with a min-heap.')
        self.assertNotContains(response, 'Edit profile')

    def test_profile_owner_sees_edit_profile_modal_and_can_update_via_ajax(self):
        self.client.login(username='purvv', password='Password!123')
        page = self.client.get(reverse('user-profile', args=[self.owner.id]))
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, 'Edit profile')
        self.assertContains(page, 'editProfileModalBackdrop')

        res = self.client.post(
            reverse('update-user'),
            {
                'name': 'Purv Patel',
                'username': 'purvv',
                'email': 'purv@example.com',
                'bio': 'Updated CS bio',
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data['success'])
        self.assertEqual(data['profile']['name'], 'Purv Patel')
        self.assertEqual(data['profile']['bio'], 'Updated CS bio')

        self.owner.profile.refresh_from_db()
        self.assertEqual(self.owner.profile.name, 'Purv Patel')
        self.assertEqual(self.owner.profile.bio, 'Updated CS bio')

    def test_ajax_profile_update_returns_validation_errors(self):
        self.client.login(username='purvv', password='Password!123')
        res = self.client.post(
            reverse('update-user'),
            {'name': 'Purv', 'username': '', 'email': 'not-an-email', 'bio': ''},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(res.status_code, 400)
        data = res.json()
        self.assertFalse(data['success'])
        self.assertIn('username', data['errors'])
        self.assertIn('email', data['errors'])


class ModalEditAndDeleteTests(TestCase):
    def setUp(self):
        self.host = User.objects.create_user(username='host1', password='Password!123')
        self.other = User.objects.create_user(username='other1', password='Password!123')
        self.topic = Topic.objects.create(name='Python')
        self.room = Room.objects.create(
            host=self.host,
            topic=self.topic,
            name='Asyncio Deep Dive',
            description='Event loops',
        )
        self.msg = Message.objects.create(user=self.host, room=self.room, body='Welcome!')

    def test_ajax_update_room_by_host_and_validation(self):
        self.client.login(username='host1', password='Password!123')
        bad = self.client.post(
            reverse('update-room', args=[self.room.id]),
            {'name': '', 'topic': '', 'description': ''},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(bad.status_code, 400)
        self.assertIn('name', bad.json()['errors'])
        self.assertIn('topic', bad.json()['errors'])

        ok = self.client.post(
            reverse('update-room', args=[self.room.id]),
            {'name': 'Asyncio v2', 'topic': 'Django', 'description': 'Updated desc'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(ok.status_code, 200)
        self.assertTrue(ok.json()['success'])
        self.room.refresh_from_db()
        self.assertEqual(self.room.name, 'Asyncio v2')
        self.assertEqual(self.room.topic.name, 'Django')

    def test_ajax_update_and_delete_room_ownership_enforced(self):
        self.client.login(username='other1', password='Password!123')
        res_edit = self.client.post(
            reverse('update-room', args=[self.room.id]),
            {'name': 'Hacked', 'topic': 'Python', 'description': ''},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(res_edit.status_code, 403)

        res_del = self.client.post(
            reverse('delete-room', args=[self.room.id]),
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(res_del.status_code, 403)
        self.assertTrue(Room.objects.filter(id=self.room.id).exists())

    def test_ajax_delete_message_and_room(self):
        self.client.login(username='host1', password='Password!123')
        res_msg = self.client.post(
            reverse('delete-message', args=[self.msg.id]),
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(res_msg.status_code, 200)
        self.assertTrue(res_msg.json()['success'])
        self.assertFalse(Message.objects.filter(id=self.msg.id).exists())

        res_room = self.client.post(
            reverse('delete-room', args=[self.room.id]),
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(res_room.status_code, 200)
        self.assertTrue(res_room.json()['success'])
        self.assertFalse(Room.objects.filter(id=self.room.id).exists())


class HomepageTopicsAndSearchTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='searcher',
            email='private_secret@example.com',
            password='Password!123',
        )
        self.user.profile.name = 'Ada Lovelace'
        self.user.profile.save()
        self.topic = Topic.objects.create(name='Machine learning')
        self.room = Room.objects.create(
            host=self.user,
            topic=self.topic,
            name='Neural Networks 101',
            description='Backprop basics',
        )

    def test_homepage_has_expandable_topics_and_no_old_topics_route(self):
        for name in ['Python', 'Django', 'React', 'C++', 'Algorithms', 'Databases']:
            Topic.objects.create(name=name)

        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'sbMoreTopicsBtn')
        self.assertContains(response, 'sbBrowseTopicsList')
        self.assertContains(response, 'sbTopicsSearchToggleBtn')
        self.assertContains(response, 'sbTopicsSearchWrap')
        self.assertContains(response, 'sbTopicFilterInput')
        self.assertContains(response, 'Machine learning')

        html = response.content.decode()
        sidebar_start = html.index('id="sbBrowseTopicsList"')
        sidebar_end = html.index('id="sbTopicsEmpty"')
        sidebar_html = html[sidebar_start:sidebar_end]
        self.assertEqual(sidebar_html.count('data-topic-name="machine learning"'), 1)
        self.assertEqual(sidebar_html.count('data-topic-name="databases"'), 1)

        old_topics = self.client.get('/topics/')
        self.assertEqual(old_topics.status_code, 404)

    def test_search_suggestions_returns_topics_rooms_people_without_private_fields(self):
        empty = self.client.get(reverse('search-suggestions'), {'q': '   '})
        self.assertEqual(empty.status_code, 200)
        self.assertEqual(empty.json(), {'topics': [], 'rooms': [], 'people': []})

        res_topic = self.client.get(reverse('search-suggestions'), {'q': 'machine'})
        self.assertEqual(res_topic.status_code, 200)
        data_t = res_topic.json()
        self.assertEqual(len(data_t['topics']), 1)
        self.assertEqual(data_t['topics'][0]['name'], 'Machine learning')
        self.assertEqual(len(data_t['rooms']), 1)
        self.assertEqual(data_t['rooms'][0]['name'], 'Neural Networks 101')

        res_person = self.client.get(reverse('search-suggestions'), {'q': 'ada'})
        self.assertEqual(res_person.status_code, 200)
        data_p = res_person.json()
        self.assertEqual(len(data_p['people']), 1)
        self.assertEqual(data_p['people'][0]['username'], 'searcher')
        self.assertNotIn('email', data_p['people'][0])
        self.assertNotIn('private_secret@example.com', res_person.content.decode())

