import re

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
