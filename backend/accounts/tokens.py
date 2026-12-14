from django.contrib.auth.tokens import PasswordResetTokenGenerator


class LinkTokenGenerator(PasswordResetTokenGenerator):
    """Django's hash (pk, password, last_login, email, timestamp) plus link_version.

    Keep the default hash: it makes links one-use (password) and ends them when the email changes.
    """

    def _make_hash_value(self, user, timestamp):
        return f"{super()._make_hash_value(user, timestamp)}{user.link_version}"


link_token_generator = LinkTokenGenerator()
