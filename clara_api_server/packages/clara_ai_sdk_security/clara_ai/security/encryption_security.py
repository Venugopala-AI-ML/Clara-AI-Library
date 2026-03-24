"""This module provides a framework for symmetric and asymmetric encryption using Python. It includes classes for handling encryption and decryption of objects, strings, and bytes, using both symmetric (AES) and asymmetric (RSA, X25519) algorithms.

Important Classes:
- SymmetricEncryptedMessage: Represents an encrypted message with AES.
- SymmetricEncryptionSecurity: Handles symmetric encryption and decryption using AES.
- BaseAsymmetricEncryptionSecurity: Abstract base class for asymmetric encryption security.
- AsymmetricEncryptionSecurityX25519: Manages X25519 asymmetric encryption.
- AsymmetricEncryptionSecurityRSA: Manages RSA asymmetric encryption.
- EncryptableBytes: Extends bytes to include encryption methods.
- EncryptableStr: Extends str to include encryption methods.
- EncryptableObject: Generic class for encryptable objects.
- EncryptableBaseModel: Pydantic model that supports field encryption.

Important Functions:
- convert_object_to_pickle_bytes: Converts an object to pickle bytes.
- convert_pickle_bytes_to_object: Converts pickle bytes back to an object.

Example Usage:
```py
# Symmetric Encryption
symmetric_key = secrets.token_bytes(32)
symmetric_security = SymmetricEncryptionSecurity.create_instance(symmetric_key)
encrypted_message = symmetric_security.encrypt("Hello, World!")
decrypted_message = symmetric_security.decrypt(encrypted_message)

# Asymmetric Encryption with RSA
asymmetric_security_rsa = AsymmetricEncryptionSecurityRSA.create_instance()
encrypted_data = asymmetric_security_rsa.encrypt("Hello, World!")
decrypted_data = asymmetric_security_rsa.decrypt(encrypted_data)

# Asymmetric Encryption with X25519
asymmetric_security_x25519 = AsymmetricEncryptionSecurityX25519.create_instance()
peer_key = AsymmetricEncryptionSecurityX25519.create_instance().public_key
symmetric_key = asymmetric_security_x25519.exchange(b"info", b"salt", peer_key)

"""
import abc
import pickle
import secrets
from io import BytesIO

from beartype.door import infer_hint, is_bearable
from beartype.typing import Any, Generic, Optional, Tuple, TypeVar, Union, cast
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa, x25519
from cryptography.hazmat.primitives.asymmetric.types import (
    PrivateKeyTypes,
    PublicKeyTypes,
)
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from pydantic import Field, SecretBytes, SecretStr

from clara_ai.datamodels.pydantic.auditchat_model import AuditChatModel


def convert_object_to_pickle_bytes(o: object) -> bytes:
    """Converts an object to pickle bytes.

    Parameters
    ----------
        o (object): The object to be converted.

    Returns
    -------
        bytes: The pickle byte representation of the object.

    Example Usage:

    obj = {"key": "value"}
    pickle_bytes = convert_object_to_pickle_bytes(obj)

    """
    pickle_bytes_io = BytesIO()
    pickle.dump(o, pickle_bytes_io)
    return pickle_bytes_io.getvalue()


def convert_pickle_bytes_to_object(pb: bytes) -> object:
    """Converts pickle bytes back to an object.

    Parameters
    ----------
        pb (bytes): The pickle byte representation of the object.

    Returns
    -------
        object: The original object.

    Example Usage:
    pickle_bytes = b'\x80\x04\x95\x11\x00\x00\x00\x00\x00\x00\x00}\x94\x8c\x03key\x94\x8c\x05value\x94s.'
    obj = convert_pickle_bytes_to_object(pickle_bytes)

    """
    pickle_bytes_io = BytesIO(pb)
    return pickle.load(pickle_bytes_io)


class SymmetricEncryptedMessage(AuditChatModel):
    """Represents an encrypted message with AES.

    Attributes:
        message (bytes): Encrypted Object.
        nonce (bytes): Random Data.
        tag (bytes): Auth Tag.

    Methods:
        create_instance(message: bytes, nonce: bytes, tag: bytes) -> 'SymmetricEncryptedMessage':
            Creates an instance of SymmetricEncryptedMessage.

    """

    message: bytes = Field(..., description="Encrypted Object", frozen=True)
    nonce: bytes = Field(..., description="Random Data", frozen=True)
    tag: bytes = Field(..., description="Auth Tag", frozen=True)

    @classmethod
    def create_instance(cls, message: bytes, nonce: bytes, tag: bytes) -> 'SymmetricEncryptedMessage':
        """Creates an instance of SymmetricEncryptedMessage.

        Parameters
        ----------
            message (bytes): The encrypted message.
            nonce (bytes): The nonce used in encryption.
            tag (bytes): The authentication tag.

        Returns
        -------
            SymmetricEncryptedMessage: An instance of the class.

        """
        return cls(
            message=message,
            nonce=nonce,
            tag=tag
        )


class SymmetricEncryptionSecurity(AuditChatModel):
    """Handles symmetric encryption and decryption using AES.

    Attributes:
        symmetric_key (SecretBytes): Key computed using exchange algorithm.

    Methods:
        encrypt(o: object) -> SymmetricEncryptedMessage:
            Encrypts an object.
        decrypt(msg: SymmetricEncryptedMessage) -> object:
            Decrypts an encrypted message.
        json_encrypt(o: object):
            Encrypts a JSON serializable object.
        json_decrypt(data: bytes):
            Decrypts an encrypted JSON object.
        create_instance(key: bytes) -> 'SymmetricEncryptionSecurity':
            Creates an instance of SymmetricEncryptionSecurity.

    """

    symmetric_key: SecretBytes = Field(..., description="Key computed using exchange algorithm")
    
    def encrypt(self, o: object) -> SymmetricEncryptedMessage:
        """Encrypts an object.

        Parameters
        ----------
            o (object): The object to be encrypted.

        Returns
        -------
            SymmetricEncryptedMessage: The encrypted message.

        """
        data = convert_object_to_pickle_bytes(o)
        nonce = secrets.token_bytes(12)
        cipher = Cipher(algorithms.AES(self.symmetric_key.get_secret_value()), modes.GCM(nonce), backend=default_backend())
        encryptor = cipher.encryptor()
        ciphertext = encryptor.update(data) + encryptor.finalize()
        tag = encryptor.tag
        return SymmetricEncryptedMessage(
            message=ciphertext,
            tag=tag,
            nonce=nonce
        )

    def decrypt(self, msg: SymmetricEncryptedMessage) -> object:
        """Decrypts an encrypted message.

        Parameters
        ----------
            msg (SymmetricEncryptedMessage): The encrypted message to be decrypted.

        Returns
        -------
            object: The decrypted object.

        """
        cipher = Cipher(algorithms.AES(self.symmetric_key.get_secret_value()), modes.GCM(msg.nonce, msg.tag), backend=default_backend())
        decryptor = cipher.decryptor()
        decrypted_data = decryptor.update(msg.message) + decryptor.finalize()
        return convert_pickle_bytes_to_object(decrypted_data)

    def json_encrypt(self, o: object):
        """Encrypts a JSON serializable object.

        Parameters
        ----------
            o (object): The JSON serializable object to be encrypted.

        Returns
        -------
            SymmetricEncryptedMessage: The encrypted message.

        """
        import json
        json_repr = json.dumps(o)
        return self.encrypt(json_repr)

    def json_decrypt(self, msg: SymmetricEncryptedMessage):
        """Decrypts an encrypted JSON object.

        Parameters
        ----------
            msg (bytes): The encrypted JSON data.

        Returns
        -------
            object: The decrypted JSON object.

        Raises
        ------
            TypeError: If the decrypted value is not a string.

        """
        import json
        json_repr = self.decrypt(msg)
        if not isinstance(json_repr, str):
            raise TypeError("Decrypted value was not a string")
        return json.loads(json_repr)

    @classmethod
    def create_instance(cls, key: bytes) -> 'SymmetricEncryptionSecurity':
        """Creates an instance of SymmetricEncryptionSecurity.

        Parameters
        ----------
            key (bytes): The symmetric key.

        Returns
        -------
            SymmetricEncryptionSecurity: An instance of the class.

        """
        return cls(symmetric_key=SecretBytes(key))


class BaseAsymmetricEncryptionSecurity(AuditChatModel):
    """Abstract base class for asymmetric encryption security.

    Attributes:
        key_password (Optional[SecretStr]): Password for the Private Key.

    Methods:
        create_instance(password: Optional[str] = None) -> 'BaseAsymmetricEncryptionSecurity':
            Creates an instance of the class.

    """

    key_password: Optional[SecretStr] = Field(..., description="Password for the Private Key")
    
    @property
    @abc.abstractmethod
    def private_key_bytes(self) -> SecretBytes:
        """Abstract property to get private key bytes.

        Returns:
            SecretBytes: The private key bytes.

        """
        ...

    @property
    def _private_key(self) -> PrivateKeyTypes:
        """Gets the private key.

        Returns:
            PrivateKeyTypes: The private key.

        """
        if self.key_password is not None:
            pw = self.key_password.get_secret_value()
            pwb = pw.encode('utf8')
        else:
            pwb = None
        private_key = serialization.load_pem_private_key(
            self.private_key_bytes.get_secret_value(),
            password=pwb,
            backend=default_backend()
        )
        return private_key
    
    @property
    def public_key(self) -> PublicKeyTypes:
        """Gets the public key.

        Returns:
            PublicKeyTypes: The public key.

        """
        return self._private_key.public_key()

    @classmethod
    @abc.abstractmethod
    def create_instance(cls, password: Optional[str] = None) -> 'BaseAsymmetricEncryptionSecurity':
        """Creates an instance of the class.

        Parameters
        ----------
            password (Optional[str]): Password for the private key.

        Returns
        -------
            BaseAsymmetricEncryptionSecurity: An instance of the class.

        """
        ...


class AsymmetricEncryptionSecurityX25519(BaseAsymmetricEncryptionSecurity):
    """Manages X25519 asymmetric encryption.

    Attributes:
        private_key_bytes_ (SecretBytes): Private key for use in decryption, key exchange, etc.

    Methods:
        exchange(info: bytes, salt: bytes, peer_key: 'AsymmetricEncryptionSecurityX25519') -> SymmetricEncryptionSecurity:
            Performs key exchange to derive a symmetric key.
        create_instance(password: Optional[str] = None) -> 'BaseAsymmetricEncryptionSecurity':
            Creates an instance of the class.

    """

    private_key_bytes_: SecretBytes = Field(default_factory=lambda: x25519.X25519PrivateKey.generate().private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption()
        ), description="private key for use in decryption, key exchange, etc"
    )

    @property
    def private_key_bytes(self) -> SecretBytes:
        """Gets the private key bytes.

        Returns:
            SecretBytes: The private key bytes.

        """
        return self.private_key_bytes_
    
    @property
    def _private_key(self) -> x25519.X25519PrivateKey:
        """Gets the private key.

        Returns:
            x25519.X25519PrivateKey: The private key.

        """
        return super()._private_key

    @property
    def public_key(self) -> x25519.X25519PublicKey:
        """Gets the public key.

        Returns:
            x25519.X25519PublicKey: The public key.

        """
        return self._private_key.public_key()

    def exchange(self, info: bytes, salt: bytes, peer_key: 'AsymmetricEncryptionSecurityX25519') -> SymmetricEncryptionSecurity:
        """Performs key exchange to derive a symmetric key.

        Parameters
        ----------
            info (bytes): Additional information for key derivation.
            salt (bytes): Salt for key derivation.
            peer_key (AsymmetricEncryptionSecurityX25519): The peer's public key.

        Returns
        -------
            SymmetricEncryptionSecurity: The derived symmetric key.

        """
        pubkey = peer_key.public_key
        shared_secret = self._private_key.exchange(peer_public_key=pubkey)
        symmetric_key = HKDF(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            info=info,
            backend=default_backend()
        ).derive(shared_secret)
        return SymmetricEncryptionSecurity.create_instance(key=symmetric_key)

    @classmethod
    def create_instance(cls, password: Optional[str] = None) -> 'BaseAsymmetricEncryptionSecurity':
        """Creates an instance of the class.

        Parameters
        ----------
            password (Optional[str]): Password for the private key.

        Returns
        -------
            AsymmetricEncryptionSecurityX25519: An instance of the class.

        """
        private_key = x25519.X25519PrivateKey.generate()
        if password is not None:
            encrypt_alg = serialization.BestAvailableEncryption(password=password.encode('utf8'))
        else:
            encrypt_alg = serialization.NoEncryption()
        private_key_bytes = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=encrypt_alg
        )
        return cls(private_key_bytes_=SecretBytes(private_key_bytes), key_password=password)


class AsymmetricEncryptionSecurityRSA(BaseAsymmetricEncryptionSecurity):
    """Gets the private key bytes.

    Returns:
        SecretBytes: The private key bytes.

    """

    private_key_bytes_: SecretBytes = Field(default_factory=lambda: rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048
        ).private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption()
        ), description="private key for use in decryption"
    )

    @property
    def private_key_bytes(self) -> SecretBytes:
        """Gets the private key bytes.

        Returns:
            SecretBytes: The private key bytes.

        """
        return self.private_key_bytes_

    @property
    def _private_key(self) -> rsa.RSAPrivateKey:
        """Gets the private key.

        Returns:
            rsa.RSAPrivateKey: The private key.

        """
        return super()._private_key

    @property
    def public_key(self) -> rsa.RSAPublicKey:
        """Gets the public key.

        Returns:
            rsa.RSAPublicKey: The public key.

        """
        return self._private_key.public_key()

    def _get_padding(self) -> padding.OAEP:
        """Gets the padding scheme for encryption.

        Returns:
            padding.OAEP: The padding scheme.

        """
        return padding.OAEP(
            mgf=padding.MGF1(hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=b'EncryptionSecurityClass'
        )

    def encrypt(self, o: object, salt: Optional[bytes] = None) -> bytes:
        """Encrypts an object.

        Parameters
        ----------
            o (object): The object to be encrypted.
            salt (Optional[bytes]): Optional salt for encryption.

        Returns
        -------
            bytes: The encrypted data.

        """
        our_padding = self._get_padding()
        pickled_bytes = convert_object_to_pickle_bytes(o)
        if salt is not None:
            salted_bytes_and_ints_tuple = self._insert_salt(data=pickled_bytes, salt=salt)
        else:
            salted_bytes_and_ints_tuple = (pickled_bytes, 0, 0)
        encryptable_bytes = convert_object_to_pickle_bytes(salted_bytes_and_ints_tuple)
        return self.public_key.encrypt(plaintext=encryptable_bytes, padding=our_padding)

    def decrypt(self, data: bytes) -> object:
        """Decrypts an encrypted message.

        Parameters
        ----------
            data (bytes): The encrypted data.

        Returns
        -------
            object: The decrypted object.

        """
        our_padding = self._get_padding()
        decrypted_bytes = self._private_key.decrypt(data, our_padding)
        salted_bytes_and_ints_tuple: Tuple[bytes, int, int] = cast(Tuple[bytes, int, int], convert_pickle_bytes_to_object(decrypted_bytes))
        salted_bytes = salted_bytes_and_ints_tuple[0]
        salt_position = salted_bytes_and_ints_tuple[1]
        salt_size = salted_bytes_and_ints_tuple[2]
        if salt_size > 0:
            pickled_bytes = self._remove_salt(
                salted_data=salted_bytes,
                position=salt_position,
                salt_length=salt_size
            )
        else:
            pickled_bytes = salted_bytes
        return convert_pickle_bytes_to_object(pb=pickled_bytes)

    def json_encrypt(self, o: object, salt: Optional[bytes] = None):
        """Encrypts a JSON serializable object.

        Parameters
        ----------
            o (object): The JSON serializable object to be encrypted.
            salt (Optional[bytes]): Optional salt for encryption.

        Returns
        -------
            bytes: The encrypted data.

        """
        import json
        json_repr = json.dumps(o)
        return self.encrypt(o=json_repr, salt=salt)

    def json_decrypt(self, data: bytes):
        """Decrypts an encrypted JSON object.

        Parameters
        ----------
            data (bytes): The encrypted JSON data.

        Returns
        -------
            object: The decrypted JSON object.

        Raises
        ------
            TypeError: If the decrypted value is not a string.

        """
        import json
        json_repr = self.decrypt(data=data)
        if not isinstance(json_repr, str):
            raise TypeError("Decrypted value was not a string")
        return json.loads(json_repr)

    @staticmethod
    def _insert_salt(data: bytes, salt: bytes) -> Tuple[bytes, int, int]:
        """Inserts salt into the data.

        Parameters
        ----------
            data (bytes): The data to be salted.
            salt (bytes): The salt to be inserted.

        Returns
        -------
            Tuple[bytes, int, int]: The salted data, salt position, and salt length.

        """
        data_length = len(data)
        salt_length = len(salt)
        random_index = secrets.randbelow(data_length + 1)
        salted_data = data[:random_index] + salt + data[random_index:]
        return salted_data, random_index, salt_length

    @staticmethod
    def _remove_salt(salted_data: bytes, position: int, salt_length: int) -> bytes:
        """Removes salt from the data.

        Parameters
        ----------
            salted_data (bytes): The salted data.
            position (int): The position of the salt.
            salt_length (int): The length of the salt.

        Returns
        -------
            bytes: The data without salt.

        """
        data = salted_data[:position] + salted_data[position + salt_length:]
        return data

    @classmethod
    def create_instance(cls, key_size: int = 2048, password: Optional[str] = None) -> 'AsymmetricEncryptionSecurityRSA':
        """Creates an instance of the class.

        Parameters
        ----------
            key_size (int): The size of the RSA key.
            password (Optional[str]): Password for the private key.

        Returns
        -------
            AsymmetricEncryptionSecurityRSA: An instance of the class.

        """
        private_key = rsa.generate_private_key(public_exponent=65537, key_size=key_size)
        if password is not None:
            encrypt_alg = serialization.BestAvailableEncryption(password=password.encode('utf8'))
        else:
            encrypt_alg = serialization.NoEncryption()
        private_key_bytes = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=encrypt_alg
        )
        return cls(private_key_bytes_=SecretBytes(private_key_bytes), key_password=password)


class EncryptableBytes(bytes):
    """Extends bytes to include encryption methods.

    Methods:
        encrypt(salt: bytes, key: AsymmetricEncryptionSecurityRSA) -> 'EncryptableBytes':
            Encrypts the byte data.
        decrypt(key: AsymmetricEncryptionSecurityRSA) -> 'EncryptableBytes':
            Decrypts the byte data.
        decode(encoding='utf-8', errors='strict') -> 'EncryptableStr':
            Decodes the byte data to a string.

    """

    def __new__(cls, data: bytes):
        """Creates a new instance of EncryptableBytes.

        Parameters
        ----------
            data (bytes): The byte data to be wrapped.

        Returns
        -------
            EncryptableBytes: A new instance of EncryptableBytes.

        """
        return cast(EncryptableBytes, super().__new__(cls, data))

    def encrypt(self, salt: bytes, key: AsymmetricEncryptionSecurityRSA) -> 'EncryptableBytes':
        """Encrypts the byte data.

        Parameters
        ----------
            salt (bytes): The salt for encryption.
            key (AsymmetricEncryptionSecurityRSA): The RSA encryption key.

        Returns
        -------
            EncryptableBytes: The encrypted byte data.

        """
        return self.__class__(key.encrypt(o=self, salt=salt))

    def decrypt(self, key: AsymmetricEncryptionSecurityRSA) -> 'EncryptableBytes':
        """Decrypts the byte data.

        Parameters
        ----------
            key (AsymmetricEncryptionSecurityRSA): The RSA decryption key.

        Returns
        -------
            EncryptableBytes: The decrypted byte data.

        """
        value = cast(EncryptableBytes, key.decrypt(data=self))
        return self.__class__(value)

    def decode(self, /, encoding='utf-8', errors='strict') -> 'EncryptableStr':
        """Decodes the byte data to a string.

        Parameters
        ----------
            encoding (str): The encoding format. Default is 'utf-8'.
            errors (str): The error handling scheme. Default is 'strict'.

        Returns
        -------
            EncryptableStr: The decoded string.

        """
        return EncryptableStr(super().decode(encoding=encoding, errors=errors))


class EncryptableStr(str):
    """Extends str to include encryption methods.

    Methods:
        encode(encoding='utf-8', errors='strict') -> EncryptableBytes:
            Encodes the string to bytes.
        encrypt(salt: bytes, key: AsymmetricEncryptionSecurityRSA) -> 'EncryptableStr':
            Encrypts the string data.
        decrypt(key: AsymmetricEncryptionSecurityRSA) -> 'EncryptableStr':
            Decrypts the string data.

    """

    def __new__(cls, data: str) -> 'EncryptableStr':
        """Creates a new instance of EncryptableStr.

        Parameters
        ----------
            data (str): The string data to be wrapped.

        Returns
        -------
            EncryptableStr: A new instance of EncryptableStr.

        """
        return cast(EncryptableStr, super().__new__(cls, data))

    def encode(self, /, encoding='utf-8', errors='strict') -> EncryptableBytes:
        """Encodes the string to bytes.

        Parameters
        ----------
            encoding (str): The encoding format. Default is 'utf-8'.
            errors (str): The error handling scheme. Default is 'strict'.

        Returns
        -------
            EncryptableBytes: The encoded byte data.

        """
        # Encode the string to bytes using the specified encoding
        return EncryptableBytes(super().encode(encoding=encoding, errors=errors))

    def encrypt(self, salt: bytes, key: AsymmetricEncryptionSecurityRSA) -> 'EncryptableStr':
        """Encrypts the string data.

        Parameters
        ----------
            salt (bytes): The salt for encryption.
            key (AsymmetricEncryptionSecurityRSA): The RSA encryption key.

        Returns
        -------
            EncryptableStr: The encrypted string data.

        """
        import base64
        str_bytes = super().encode('utf8')
        encrypted_value = key.encrypt(o=str_bytes, salt=salt)
        b64_bytes = base64.b64encode(encrypted_value)
        b64_str = b64_bytes.decode('utf8')
        return EncryptableStr(b64_str)

    def decrypt(self, key: AsymmetricEncryptionSecurityRSA) -> 'EncryptableStr':
        """Decrypts the string data.

        Parameters
        ----------
            key (AsymmetricEncryptionSecurityRSA): The RSA decryption key.

        Returns
        -------
            EncryptableStr: The decrypted string data.

        """
        import base64
        b64_bytes = self.encode('utf8')
        encrypted_value = base64.b64decode(b64_bytes)
        str_bytes: bytes = cast(bytes, key.decrypt(data=encrypted_value))
        original_str = str_bytes.decode('utf8')
        return EncryptableStr(original_str)


T = TypeVar('T')


class EncryptableObject(Generic[T], abc.ABC):
    """Generic class for encryptable objects.

    Attributes:
        value (Union[bytes, T]): The value to be encrypted or decrypted.

    Methods:
        encrypt(salt: bytes, key: AsymmetricEncryptionSecurityRSA):
            Encrypts the object.
        decrypt(key: AsymmetricEncryptionSecurityRSA):
            Decrypts the object.

    """

    def __init__(self, value: T):
        """Initializes an instance of EncryptableObject.

        Parameters
        ----------
            value (T): The value to be encrypted or decrypted.

        """
        self._value: Union[bytes, T] = value

    @property
    def value(self) -> Union[bytes, T]:
        """Gets the value of the object.

        Returns:
            Union[bytes, T]: The value of the object.

        """
        return self._value

    def encrypt(self, salt: bytes, key: AsymmetricEncryptionSecurityRSA):
        """Encrypts the object.

        Parameters
        ----------
            salt (bytes): The salt for encryption.
            key (AsymmetricEncryptionSecurityRSA): The RSA encryption key.

        """
        self._value = key.encrypt(o=self._value, salt=salt)

    def decrypt(self, key: AsymmetricEncryptionSecurityRSA):
        """Decrypts the object.

        Parameters
        ----------
            key (AsymmetricEncryptionSecurityRSA): The RSA decryption key.

        """
        self._value = key.decrypt(data=self._value)


ImmutableEncryptable = Union[EncryptableStr, EncryptableBytes]
EncryptableTypes = Union[ImmutableEncryptable, EncryptableObject[Any]]
PydanticSecretTypes = Union[SecretStr, SecretBytes]


class EncryptableBaseModel(AuditChatModel):
    """Pydantic model that supports field encryption.

    Methods:
        encrypt(key: AsymmetricEncryptionSecurityRSA, salt: Optional[bytes] = None):
            Encrypts the fields of the model.
        decrypt(key: AsymmetricEncryptionSecurityRSA):
            Decrypts the fields of the model.

    """

    def __init__(self, *args, **kwargs):
        """Initializes an instance of EncryptableBaseModel.

        Parameters
        ----------
            key (Optional[AsymmetricEncryptionSecurityRSA]): The RSA encryption key.
            salt (Optional[bytes]): The salt for encryption.

        Raises
        ------
            ValueError: If salt is provided without a key.

        """
        if 'key' in kwargs:
            key = kwargs['key']
            kwargs.pop('key')
        else:
            key = None
        if 'salt' in kwargs:
            salt = kwargs['salt']
            kwargs.pop('salt')
        else:
            salt = None
        if salt is not None and key is None:
            raise ValueError("Cannot provide salt without key")
        super().__init__(*args, **kwargs)
        if key is not None:
            self.encrypt(key=key, salt=salt)

    def encrypt(self, key: AsymmetricEncryptionSecurityRSA, salt: Optional[bytes] = None):
        """Encrypts the fields of the model.

        Parameters
        ----------
            key (AsymmetricEncryptionSecurityRSA): The RSA encryption key.
            salt (Optional[bytes]): The salt for encryption.

        """
        for field_name, field_info in self.model_fields.items():
            value = getattr(self, field_name)
            if is_bearable(value, EncryptableTypes):
                # encrypt directly
                if is_bearable(value, ImmutableEncryptable):
                    enc_value = value.encrypt(key=key, salt=salt)
                    setattr(self, field_name, enc_value)
                else:
                    value.encrypt(key=key, salt=salt)
            elif is_bearable(value, PydanticSecretTypes) and is_bearable(value.get_secret_value(), EncryptableTypes):
                # encrypt secret value and re-wrap
                if is_bearable(value, SecretStr):
                    wrapping_class = SecretStr
                elif is_bearable(value, SecretBytes):
                    wrapping_class = SecretBytes
                else:
                    raise TypeError(f"unknown type: {infer_hint(value)}")
                secret_value: ImmutableEncryptable = value.get_secret_value()
                enc_secret_value = secret_value.encrypt(key=key, salt=salt)
                wrapped_enc_secret_value = wrapping_class(enc_secret_value)
                setattr(self, field_name, wrapped_enc_secret_value)
            else:
                continue

    def decrypt(self, key: AsymmetricEncryptionSecurityRSA):
        """Decrypts the fields of the model.

        Parameters
        ----------
            key (AsymmetricEncryptionSecurityRSA): The RSA decryption key.

        """
        for field_name, field_info in self.model_fields.items():
            value = getattr(self, field_name)
            if is_bearable(value, EncryptableTypes):
                # encrypt directly
                if is_bearable(value, ImmutableEncryptable):
                    enc_value = value.decrypt(key=key)
                    setattr(self, field_name, enc_value)
                else:
                    value.decrypt(key=key)
            elif is_bearable(value, PydanticSecretTypes) and is_bearable(value.get_secret_value(), EncryptableTypes):
                # encrypt secret value and re-wrap
                if is_bearable(value, SecretStr):
                    wrapping_class = SecretStr
                elif is_bearable(value, SecretBytes):
                    wrapping_class = SecretBytes
                else:
                    raise TypeError(f"unknown type: {infer_hint(value)}")
                secret_value: ImmutableEncryptable = value.get_secret_value()
                enc_secret_value = secret_value.decrypt(key=key)
                wrapped_enc_secret_value = wrapping_class(enc_secret_value)
                setattr(self, field_name, wrapped_enc_secret_value)
            else:
                continue