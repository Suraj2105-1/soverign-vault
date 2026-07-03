import secrets
from typing import List, Tuple, Dict
import dkg.secp256k1_math as ec

N = ec.get_order()
G = ec.get_generator()

class ProactiveRefresher:
    """Manages proactive secret share refreshing for a DKG participant"""
    def __init__(self, participant_id: int, threshold: int, total_participants: int):
        self.id = participant_id
        self.t = threshold
        self.n = total_participants
        
        # Update polynomial coeffs: u_i(x) = 0 + b_1*x + b_2*x^2 + ... + b_t*x^t (constant coefficient is 0)
        self.coeffs: List[int] = []
        # Commitments: D_j = b_j * G, D_0 = Infinity/None
        self.commitments: List[Tuple[int, int]] = []
        # Received update shares from other participants: sender_id -> update_value
        self.received_updates: Dict[int, int] = {}

    def generate_update_polynomial(self) -> List[Tuple[int, int]]:
        """Generate update polynomial with constant term 0 and its commitments"""
        self.coeffs = [0] + [secrets.randbelow(N) for _ in range(self.t)]
        self.commitments = [ec.point_mul(coeff, G) for coeff in self.coeffs]
        return self.commitments

    def get_update_shares(self) -> Dict[int, int]:
        """Generate update shares u_i(j) for other participants j"""
        shares = {}
        for j in range(1, self.n + 1):
            if j != self.id:
                shares[j] = self.evaluate_update_polynomial(j)
        return shares

    def evaluate_update_polynomial(self, x: int) -> int:
        """Evaluate update polynomial u_i(x) mod N"""
        result = 0
        power = 1
        for coeff in self.coeffs:
            result = (result + coeff * power) % N
            power = (power * x) % N
        return result

    def verify_and_store_update(self, sender_id: int, update_share: int, sender_commitments: List[Tuple[int, int]]) -> bool:
        """
        Verify that: update_share * G == sum(id^j * D_{sender,j})
        Note that constant term D_0 is None (Infinity)
        """
        lhs = ec.point_mul(update_share, G)

        rhs = None
        power = 1
        for j, D_j in enumerate(sender_commitments):
            if j > 0:  # skip constant term which is None
                term = ec.point_mul(power, D_j)
                rhs = ec.point_add(rhs, term)
            power = (power * self.id) % N

        if lhs == rhs:
            self.received_updates[sender_id] = update_share
            return True
        return False

    def compute_new_share(self, old_share: int) -> int:
        """Compute new randomized private key share: x_i' = x_i + sum(u_k(i))"""
        own_update = self.evaluate_update_polynomial(self.id)
        total_update = own_update
        
        for update in self.received_updates.values():
            total_update = (total_update + update) % N
            
        new_share = (old_share + total_update) % N
        return new_share
