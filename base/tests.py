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
