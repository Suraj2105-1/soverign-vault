import secrets
from typing import List, Tuple, Dict
import dkg.secp256k1_math as ec

N = ec.get_order()
G = ec.get_generator()

class FeldmanVSSDealer:
    """Represents a single trusted dealer sharing a secret using Feldman VSS"""
    def __init__(self, secret: int, threshold: int, total_participants: int):
        self.secret = secret
        self.t = threshold
        self.n = total_participants
        
        # Generate random polynomial: f(x) = secret + a_1*x + ... + a_t*x^t
        self.coeffs = [self.secret] + [secrets.randbelow(N) for _ in range(self.t)]
        
        # Compute commitments: C_j = a_j * G
        self.commitments = [ec.point_mul(coeff, G) for coeff in self.coeffs]

    def get_share_for(self, participant_id: int) -> int:
        """Evaluate polynomial at participant_id to get their secret share"""
        result = 0
        power = 1
        for coeff in self.coeffs:
            result = (result + coeff * power) % N
            power = (power * participant_id) % N
        return result

    def get_commitments(self) -> List[Tuple[int, int]]:
        return self.commitments


class FeldmanVSSReceiver:
    """Represents a participant verifying a share received from the dealer"""
    def __init__(self, participant_id: int, threshold: int):
        self.id = participant_id
        self.t = threshold

    def verify_share(self, share: int, commitments: List[Tuple[int, int]]) -> bool:
        """
        Verify that: share * G == sum(id^j * C_j)
        """
        # LHS = share * G
        lhs = ec.point_mul(share, G)

        # RHS = sum(id^j * C_j)
        rhs = None
        power = 1
        for C_j in commitments:
            term = ec.point_mul(power, C_j)
            rhs = ec.point_add(rhs, term)
            power = (power * self.id) % N

        return lhs == rhs
