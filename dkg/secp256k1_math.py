# secp256k1 Curve parameters
# y^2 = x^3 + 7 (mod P_field)
P_field = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
A_coeff = 0
B_coeff = 7

# Generator point G
G_x = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
G_y = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8
G = (G_x, G_y)

# Prime order of the generator G
N_order = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141

def mod_inv(a, m):
    """Compute modular inverse using Extended Euclidean Algorithm"""
    a = a % m
    if a == 0:
        return 0
    lm, hm = 1, 0
    low, high = a, m
    while low > 1:
        r = high // low
        nm, = hm - lm * r,
        low, high = high - low * r, low
        lm, hm = nm, lm
    return lm % m

def point_is_infinity(p):
    return p is None

def point_add(p1, p2):
    """Add two points on the curve"""
    if p1 is None:
        return p2
    if p2 is None:
        return p1

    x1, y1 = p1
    x2, y2 = p2

    if x1 == x2 and (y1 + y2) % P_field == 0:
        return None  # Point at infinity

    if x1 == x2 and y1 == y2:
        return point_double(p1)

    # Slope m = (y2 - y1) / (x2 - x1)
    num = (y2 - y1) % P_field
    den = (x2 - x1) % P_field
    inv = mod_inv(den, P_field)
    m = (num * inv) % P_field

    x3 = (m * m - x1 - x2) % P_field
    y3 = (m * (x1 - x3) - y1) % P_field

    return (x3, y3)

def point_double(p):
    """Double a point on the curve"""
    if p is None:
        return None

    x, y = p
    if y == 0:
        return None

    # Slope m = (3 * x^2) / (2 * y)
    num = (3 * x * x + A_coeff) % P_field
    den = (2 * y) % P_field
    inv = mod_inv(den, P_field)
    m = (num * inv) % P_field

    x3 = (m * m - 2 * x) % P_field
    y3 = (m * (x - x3) - y) % P_field

    return (x3, y3)

def point_mul(k, p):
    """Multiply point p by scalar k"""
    if p is None or k == 0:
        return None
    k = k % N_order

    res = None
    addend = p

    while k > 0:
        if k & 1:
            res = point_add(res, addend)
        addend = point_double(addend)
        k >>= 1

    return res

def get_generator():
    return G

def get_order():
    return N_order
