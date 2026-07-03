import secrets
from typing import List, Tuple, Dict
import dkg.secp256k1_math as ec

# Prime order of the generator G
N = ec.get_order()
G = ec.get_generator()

class DKGParticipant:
    """Represents an active participant/issuer in the Pedersen DKG protocol"""
    def __init__(self, participant_id: int, threshold: int, total_participants: int):
        self.id = participant_id
        self.t = threshold
        self.n = total_participants
        
        # Secret polynomial coefficients: f(x) = a_0 + a_1*x + ... + a_t*x^t
        self.coeffs: List[int] = []
        # Commitments to coefficients: C_j = a_j * G
        self.commitments: List[Tuple[int, int]] = []
        # Received shares from other participants: sender_id -> share_value
        self.received_shares: Dict[int, int] = {}
        # Final personal secret share: x_i = sum(f_j(i)) for j=1..n
        self.final_share: int = None
        # Public verification key for this participant: Y_i = x_i * G
        self.verification_key: Tuple[int, int] = None

    def generate_polynomial(self):
        """Round 1: Generate random coefficients for degree-t polynomial"""
        self.coeffs = [secrets.randbelow(N) for _ in range(self.t + 1)]
        # Compute commitments
        self.commitments = [ec.point_mul(coeff, G) for coeff in self.coeffs]
        return self.commitments

    def get_shares_to_send(self) -> Dict[int, int]:
        """Round 2a: Generate shares f_i(j) for all other participants j"""
        shares = {}
        for j in range(1, self.n + 1):
            if j != self.id:
                shares[j] = self.evaluate_polynomial(j)
        return shares

    def evaluate_polynomial(self, x: int) -> int:
        """Evaluate polynomial f(x) = a_0 + a_1*x + ... + a_t*x^t (mod N)"""
        result = 0
        power = 1
        for coeff in self.coeffs:
            result = (result + coeff * power) % N
            power = (power * x) % N
        return result

    def verify_and_store_share(self, sender_id: int, share: int, sender_commitments: List[Tuple[int, int]]) -> bool:
        """
        Round 2b: Verify received share using Feldman commitments
        Check: share * G == sum(x^j * C_{sender,j})
        """
        # LHS = share * G
        lhs = ec.point_mul(share, G)

        # RHS = sum(id^j * C_j)
        rhs = None
        power = 1
        for C_j in sender_commitments:
            term = ec.point_mul(power, C_j)
            rhs = ec.point_add(rhs, term)
            power = (power * self.id) % N

        if lhs == rhs:
            self.received_shares[sender_id] = share
            return True
        return False

    def compute_final_share(self):
        """Compute the combined private key share x_i = sum(shares received)"""
        # Include own share: f_i(i)
        own_share = self.evaluate_polynomial(self.id)
        total_share = own_share
        
        for share in self.received_shares.values():
            total_share = (total_share + share) % N
            
        self.final_share = total_share
        self.verification_key = ec.point_mul(self.final_share, G)
        return self.final_share
