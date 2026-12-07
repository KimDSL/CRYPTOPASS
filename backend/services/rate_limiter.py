from slowapi import Limiter
from slowapi.util import get_remote_address

# Identification du client par son adresse IP
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[]
)