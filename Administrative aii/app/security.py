"""
Security measures for handling sensitive educator data
"""
import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64
import json
from fastapi import HTTPException, status
from pydantic import BaseModel

from app.config import settings


class DataEncryption:
    """Handle encryption and decryption of sensitive data"""
    
    def __init__(self):
        # In production, this should be stored securely (e.g., in environment variables)
        self.encryption_key = self._get_or_create_encryption_key()
        self.cipher_suite = Fernet(self.encryption_key)
    
    def _get_or_create_encryption_key(self) -> bytes:
        """Get or create encryption key"""
        # In production, this should be retrieved from a secure key management system
        key_string = getattr(settings, 'encryption_key', None)
        if not key_string:
            # Generate a new key (for demo purposes only)
            key_string = Fernet.generate_key().decode()
            print(f"Generated encryption key: {key_string}")
            print("WARNING: Store this key securely in production!")
        
        return key_string.encode()
    
    def encrypt_data(self, data: str) -> str:
        """Encrypt sensitive data"""
        try:
            encrypted_data = self.cipher_suite.encrypt(data.encode())
            return base64.b64encode(encrypted_data).decode()
        except Exception as e:
            raise Exception(f"Encryption failed: {str(e)}")
    
    def decrypt_data(self, encrypted_data: str) -> str:
        """Decrypt sensitive data"""
        try:
            decoded_data = base64.b64decode(encrypted_data.encode())
            decrypted_data = self.cipher_suite.decrypt(decoded_data)
            return decrypted_data.decode()
        except Exception as e:
            raise Exception(f"Decryption failed: {str(e)}")
    
    def encrypt_dict(self, data_dict: Dict[str, Any]) -> str:
        """Encrypt a dictionary"""
        json_data = json.dumps(data_dict)
        return self.encrypt_data(json_data)
    
    def decrypt_dict(self, encrypted_data: str) -> Dict[str, Any]:
        """Decrypt a dictionary"""
        json_data = self.decrypt_data(encrypted_data)
        return json.loads(json_data)


class DataMasking:
    """Handle data masking for privacy protection"""
    
    @staticmethod
    def mask_email(email: str) -> str:
        """Mask email address"""
        if "@" not in email:
            return email
        
        local, domain = email.split("@", 1)
        if len(local) <= 2:
            masked_local = "*" * len(local)
        else:
            masked_local = local[0] + "*" * (len(local) - 2) + local[-1]
        
        return f"{masked_local}@{domain}"
    
    @staticmethod
    def mask_student_id(student_id: str) -> str:
        """Mask student ID"""
        if len(student_id) <= 4:
            return "*" * len(student_id)
        return student_id[:2] + "*" * (len(student_id) - 4) + student_id[-2:]
    
    @staticmethod
    def mask_phone(phone: str) -> str:
        """Mask phone number"""
        if len(phone) <= 4:
            return "*" * len(phone)
        return phone[:3] + "*" * (len(phone) - 6) + phone[-3:]
    
    @staticmethod
    def mask_name(name: str) -> str:
        """Mask name (keep first letter and last letter)"""
        if len(name) <= 2:
            return "*" * len(name)
        return name[0] + "*" * (len(name) - 2) + name[-1]


class AccessControl:
    """Handle access control and permissions"""
    
    def __init__(self):
        self.permissions = {
            "admin": [
                "read:all_data",
                "write:all_data",
                "delete:all_data",
                "manage:users",
                "manage:system"
            ],
            "educator": [
                "read:own_data",
                "write:own_data",
                "read:student_data",
                "write:student_data",
                "read:course_data",
                "write:course_data"
            ],
            "student": [
                "read:own_data",
                "read:course_data"
            ]
        }
    
    def check_permission(self, user_role: str, permission: str) -> bool:
        """Check if user has permission"""
        user_permissions = self.permissions.get(user_role, [])
        return permission in user_permissions
    
    def filter_data_by_permission(self, data: Dict[str, Any], user_role: str, user_id: str) -> Dict[str, Any]:
        """Filter data based on user permissions"""
        if user_role == "admin":
            return data  # Admins can see everything
        
        filtered_data = {}
        
        for key, value in data.items():
            if key in ["educator_id", "created_by"]:
                # Users can only see their own data
                if value == user_id or self.check_permission(user_role, "read:all_data"):
                    filtered_data[key] = value
            elif key in ["student_data", "grades", "attendance"]:
                # Only educators and admins can see student data
                if self.check_permission(user_role, "read:student_data"):
                    filtered_data[key] = value
            elif key in ["sensitive_info", "personal_data"]:
                # Only admins can see sensitive info
                if self.check_permission(user_role, "read:all_data"):
                    filtered_data[key] = value
            else:
                # Default: allow access
                filtered_data[key] = value
        
        return filtered_data


class AuditLogger:
    """Handle audit logging for security compliance"""
    
    def __init__(self):
        self.audit_logs = []
    
    def log_access(self, user_id: str, resource: str, action: str, success: bool, details: str = ""):
        """Log access attempt"""
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "user_id": user_id,
            "resource": resource,
            "action": action,
            "success": success,
            "details": details,
            "ip_address": "unknown",  # Would be populated from request
            "user_agent": "unknown"   # Would be populated from request
        }
        self.audit_logs.append(log_entry)
        
        # In production, this would be written to a secure audit log
        print(f"AUDIT: {json.dumps(log_entry)}")
    
    def log_data_access(self, user_id: str, data_type: str, record_id: str, action: str):
        """Log data access"""
        self.log_access(
            user_id=user_id,
            resource=f"{data_type}:{record_id}",
            action=action,
            success=True,
            details=f"Accessed {data_type} record {record_id}"
        )
    
    def log_data_modification(self, user_id: str, data_type: str, record_id: str, action: str, changes: Dict[str, Any]):
        """Log data modification"""
        self.log_access(
            user_id=user_id,
            resource=f"{data_type}:{record_id}",
            action=action,
            success=True,
            details=f"Modified {data_type} record {record_id}. Changes: {json.dumps(changes)}"
        )
    
    def log_failed_access(self, user_id: str, resource: str, action: str, reason: str):
        """Log failed access attempt"""
        self.log_access(
            user_id=user_id,
            resource=resource,
            action=action,
            success=False,
            details=f"Access denied: {reason}"
        )
    
    def get_audit_logs(self, user_id: str = None, start_date: datetime = None, end_date: datetime = None) -> List[Dict[str, Any]]:
        """Get audit logs with optional filtering"""
        filtered_logs = self.audit_logs
        
        if user_id:
            filtered_logs = [log for log in filtered_logs if log["user_id"] == user_id]
        
        if start_date:
            filtered_logs = [log for log in filtered_logs if datetime.fromisoformat(log["timestamp"]) >= start_date]
        
        if end_date:
            filtered_logs = [log for log in filtered_logs if datetime.fromisoformat(log["timestamp"]) <= end_date]
        
        return filtered_logs


class DataRetention:
    """Handle data retention policies"""
    
    def __init__(self):
        self.retention_policies = {
            "student_data": 7 * 365,  # 7 years
            "grade_records": 7 * 365,  # 7 years
            "attendance_records": 5 * 365,  # 5 years
            "communication_logs": 3 * 365,  # 3 years
            "audit_logs": 10 * 365,  # 10 years
            "meeting_records": 3 * 365,  # 3 years
            "compliance_reports": 7 * 365,  # 7 years
        }
    
    def should_retain_data(self, data_type: str, created_date: datetime) -> bool:
        """Check if data should be retained based on retention policy"""
        retention_days = self.retention_policies.get(data_type, 365)  # Default 1 year
        retention_date = created_date + timedelta(days=retention_days)
        return datetime.utcnow() < retention_date
    
    def get_expired_data(self, data_type: str, all_records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Get records that have expired based on retention policy"""
        retention_days = self.retention_policies.get(data_type, 365)
        cutoff_date = datetime.utcnow() - timedelta(days=retention_days)
        
        expired_records = []
        for record in all_records:
            created_date = record.get("created_at")
            if isinstance(created_date, str):
                created_date = datetime.fromisoformat(created_date)
            
            if created_date < cutoff_date:
                expired_records.append(record)
        
        return expired_records


class SecurityValidator:
    """Validate data for security compliance"""
    
    @staticmethod
    def validate_email(email: str) -> bool:
        """Validate email format"""
        import re
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None
    
    @staticmethod
    def validate_student_id(student_id: str) -> bool:
        """Validate student ID format"""
        # Basic validation - should be alphanumeric and reasonable length
        return student_id.isalnum() and 4 <= len(student_id) <= 20
    
    @staticmethod
    def sanitize_input(input_string: str) -> str:
        """Sanitize user input to prevent injection attacks"""
        if not isinstance(input_string, str):
            return str(input_string)
        
        # Remove potentially dangerous characters
        dangerous_chars = ['<', '>', '"', "'", '&', ';', '(', ')', '|', '`']
        sanitized = input_string
        for char in dangerous_chars:
            sanitized = sanitized.replace(char, '')
        
        return sanitized.strip()
    
    @staticmethod
    def validate_file_upload(filename: str, file_size: int, allowed_extensions: List[str] = None) -> bool:
        """Validate file upload"""
        if allowed_extensions is None:
            allowed_extensions = ['.pdf', '.doc', '.docx', '.txt', '.csv', '.xlsx']
        
        # Check file extension
        if not any(filename.lower().endswith(ext) for ext in allowed_extensions):
            return False
        
        # Check file size (max 10MB)
        max_size = 10 * 1024 * 1024  # 10MB
        if file_size > max_size:
            return False
        
        return True


class SecureDataHandler:
    """Main class for handling secure data operations"""
    
    def __init__(self):
        self.encryption = DataEncryption()
        self.masking = DataMasking()
        self.access_control = AccessControl()
        self.audit_logger = AuditLogger()
        self.data_retention = DataRetention()
        self.validator = SecurityValidator()
    
    def secure_store_data(self, data: Dict[str, Any], data_type: str, user_id: str) -> Dict[str, Any]:
        """Securely store data with encryption and validation"""
        try:
            # Validate and sanitize data
            validated_data = {}
            for key, value in data.items():
                if isinstance(value, str):
                    validated_data[key] = self.validator.sanitize_input(value)
                else:
                    validated_data[key] = value
            
            # Encrypt sensitive fields
            sensitive_fields = ["student_id", "email", "phone", "ssn", "personal_notes"]
            for field in sensitive_fields:
                if field in validated_data:
                    validated_data[field] = self.encryption.encrypt_data(str(validated_data[field]))
            
            # Log the data storage
            self.audit_logger.log_data_modification(
                user_id=user_id,
                data_type=data_type,
                record_id="new",
                action="create",
                changes={"data_type": data_type, "fields_count": len(validated_data)}
            )
            
            return validated_data
            
        except Exception as e:
            self.audit_logger.log_failed_access(
                user_id=user_id,
                resource=data_type,
                action="store",
                reason=f"Storage failed: {str(e)}"
            )
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to securely store data"
            )
    
    def secure_retrieve_data(self, data: Dict[str, Any], data_type: str, user_id: str, user_role: str) -> Dict[str, Any]:
        """Securely retrieve data with decryption and access control"""
        try:
            # Decrypt sensitive fields
            sensitive_fields = ["student_id", "email", "phone", "ssn", "personal_notes"]
            decrypted_data = data.copy()
            for field in sensitive_fields:
                if field in decrypted_data and decrypted_data[field]:
                    try:
                        decrypted_data[field] = self.encryption.decrypt_data(decrypted_data[field])
                    except Exception:
                        # If decryption fails, the field might not be encrypted
                        pass
            
            # Apply access control filtering
            filtered_data = self.access_control.filter_data_by_permission(
                decrypted_data, user_role, user_id
            )
            
            # Apply data masking based on user role
            if user_role != "admin":
                masked_data = {}
                for key, value in filtered_data.items():
                    if key == "email" and isinstance(value, str):
                        masked_data[key] = self.masking.mask_email(value)
                    elif key == "student_id" and isinstance(value, str):
                        masked_data[key] = self.masking.mask_student_id(value)
                    elif key == "phone" and isinstance(value, str):
                        masked_data[key] = self.masking.mask_phone(value)
                    elif key == "name" and isinstance(value, str):
                        masked_data[key] = self.masking.mask_name(value)
                    else:
                        masked_data[key] = value
                filtered_data = masked_data
            
            # Log the data access
            record_id = data.get("id", "unknown")
            self.audit_logger.log_data_access(
                user_id=user_id,
                data_type=data_type,
                record_id=str(record_id),
                action="read"
            )
            
            return filtered_data
            
        except Exception as e:
            self.audit_logger.log_failed_access(
                user_id=user_id,
                resource=data_type,
                action="retrieve",
                reason=f"Retrieval failed: {str(e)}"
            )
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to securely retrieve data"
            )
    
    def check_data_retention(self, data_type: str, records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Check which records should be retained based on retention policy"""
        retained_records = []
        for record in records:
            created_date = record.get("created_at")
            if isinstance(created_date, str):
                created_date = datetime.fromisoformat(created_date)
            elif isinstance(created_date, datetime):
                pass
            else:
                continue
            
            if self.data_retention.should_retain_data(data_type, created_date):
                retained_records.append(record)
        
        return retained_records


# Global security handler instance
security_handler = SecureDataHandler()
