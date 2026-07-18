"""
Authentication and license management utilities
"""
import jwt
import secrets
import hashlib
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from cryptography.fernet import Fernet
from passlib.context import CryptContext
from config.settings import settings

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class LicenseManager:
    """License generation and validation manager"""
    
    def __init__(self):
        self.encryption_key = settings.license_encryption_key.encode()
        self.fernet = Fernet(Fernet.generate_key())  # This should be consistent
    
    def generate_license_key(self, phone_number: str, client_name: str) -> str:
        """Generate a unique license key"""
        # Create a unique identifier combining phone number, client name, and timestamp
        unique_data = f"{phone_number}:{client_name}:{datetime.utcnow().isoformat()}"
        
        # Hash the data for security
        hash_object = hashlib.sha256(unique_data.encode())
        base_key = hash_object.hexdigest()
        
        # Add a random component for additional security
        random_component = secrets.token_hex(16)
        
        # Combine and create final license key
        license_key = f"LK{base_key[:32]}{random_component}"
        
        return license_key
    
    def encrypt_license_data(self, data: Dict[str, Any]) -> str:
        """Encrypt license data for secure storage"""
        json_data = str(data).encode()
        encrypted_data = self.fernet.encrypt(json_data)
        return encrypted_data.decode()
    
    def decrypt_license_data(self, encrypted_data: str) -> Dict[str, Any]:
        """Decrypt license data"""
        try:
            decrypted_data = self.fernet.decrypt(encrypted_data.encode())
            return eval(decrypted_data.decode())
        except Exception:
            return {}
    
    def validate_license_format(self, license_key: str) -> bool:
        """Validate license key format"""
        return (
            len(license_key) >= 64 and
            license_key.startswith("LK") and
            license_key[2:].isalnum()
        )

class JWTManager:
    """JWT token management for authentication"""
    
    @staticmethod
    def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
        """Create JWT access token"""
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=settings.access_token_expire_minutes)
        
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(to_encode, settings.secret_key, algorithm=settings.jwt_algorithm)
        return encoded_jwt
    
    @staticmethod
    def verify_token(token: str) -> Optional[Dict[str, Any]]:
        """Verify and decode JWT token"""
        try:
            payload = jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
            return payload
        except jwt.PyJWTError:
            return None
    
    @staticmethod
    def get_license_id_from_token(token: str) -> Optional[str]:
        """Extract license ID from JWT token"""
        payload = JWTManager.verify_token(token)
        if payload:
            return payload.get("license_id")
        return None

class SecurityUtils:
    """General security utilities"""
    
    @staticmethod
    def hash_password(password: str) -> str:
        """Hash password using bcrypt"""
        return pwd_context.hash(password)
    
    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """Verify password against hash"""
        return pwd_context.verify(plain_password, hashed_password)
    
    @staticmethod
    def generate_hardware_fingerprint(user_agent: str, ip_address: str) -> str:
        """Generate hardware fingerprint for device binding"""
        fingerprint_data = f"{user_agent}:{ip_address}"
        return hashlib.sha256(fingerprint_data.encode()).hexdigest()
    
    @staticmethod
    def is_license_expired(expires_at: datetime) -> bool:
        """Check if license has expired"""
        return datetime.utcnow() > expires_at
    
    @staticmethod
    def days_until_expiry(expires_at: datetime) -> int:
        """Calculate days until license expiry"""
        delta = expires_at - datetime.utcnow()
        return max(0, delta.days)

# Global instances
license_manager = LicenseManager()
jwt_manager = JWTManager()
security_utils = SecurityUtils()