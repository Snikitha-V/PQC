from cryptography.hazmat.primitives.asymmetric import rsa as rsa_alias
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey as XKey

key = rsa_alias.generate_private_key(public_exponent=65537, key_size=2048)
key.sign(data, padding, algorithm)
key.decrypt(ciphertext, padding)
pub = key.public_key()
pub.verify(signature, data, padding, algorithm)
pub.encrypt(data, padding)
xkey = XKey.generate()
xkey.exchange(peer)
