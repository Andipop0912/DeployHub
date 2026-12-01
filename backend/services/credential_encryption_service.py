import os
import base64
import hashlib
from cryptography.fernet import Fernet
from config import Config

class CredentialEncryptionService:
    """
    Service for securely encrypting and decrypting cloud provider credentials.
    Uses Fernet symmetric encryption with a SHA-256 derived key from DeployHub's secret key.
    """
    @staticmethod
    def _get_fernet() -> Fernet:
        # Get key from environment/config
        key_src = os.getenv("ENCRYPTION_KEY") or Config.SECRET_KEY or "GENERATE_A_LONG_RANDOM_SECRET_HERE"
        # Derive a 32-byte key using sha256 to ensure it's a valid Fernet key
        key_bytes = hashlib.sha256(key_src.encode("utf-8")).digest()
        fernet_key = base64.urlsafe_b64encode(key_bytes)
        return Fernet(fernet_key)

    @classmethod
    def encrypt(cls, plaintext: str) -> str:
        if plaintext is None:
            return None
        # Handle empty string cleanly
        if plaintext == "":
            return ""
        f = cls._get_fernet()
        return f.encrypt(plaintext.encode("utf-8")).decode("utf-8")

    @classmethod
    def decrypt(cls, ciphertext: str) -> str:
        if ciphertext is None:
            return None
        if ciphertext == "":
            return ""
        f = cls._get_fernet()
        try:
            return f.decrypt(ciphertext.encode("utf-8")).decode("utf-8")
        except Exception:
            # Fallback if somehow decryption fails or the value is stored in plaintext (e.g. for testing/migration)
            return ciphertext
