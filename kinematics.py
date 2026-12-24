"""
Cinematica piciorului

Planul sagital, x înainte, y în sus. Toate punctele sunt date față de șold.

    theta - unghiul șoldului  (unghiul coapsei față de verticală, + = înainte)  [rad]
    zeta  - unghiul genunchiului (flexia genunchiului, 0 = picior drept)       [rad]
    u     - lungimea coapsei (șold -> genunchi)                                [m]
    L     - lungimea gambei (genunchi -> gleznă)                               [m]

Cinematica directă:
    x = u*sin(theta) + L*sin(theta - zeta)
    y = -u*cos(theta) - L*cos(theta - zeta)

Jacobianul:
    J = [[u*cos(th) + L*cos(th-ze), -L*cos(th-ze)],
         [u*sin(th) + L*sin(th-ze), -L*sin(th-ze)]]
    det J = u*L*sin(zeta)   -> singular când piciorul este drept (zeta = 0)

Cinematica inversă:
    [d_theta, d_zeta]^T = J^-1 * [dx, dy]^T
Lângă singularitate (|sin zeta| < EPS_SING) nu se folosește J^-1; se aplică
în schimb incremente predeterminate (metoda de evitare a singularităților din curs).
"""
import numpy as np

EPS_SING = 0.06   # sub această valoare a |sin(zeta)| -> zonă singulară (aprox. 3,4 grade)
DZ_PRE = 0.01     # incrementul predeterminat al genunchiului lângă singularitate [rad]
MAX_STEP = 0.15   # limita unei corecții cu Jacobianul [rad]


def fk_leg(theta, zeta, u, L):
    """Întoarce (genunchi, gleznă) față de șold."""
    knee = np.array([u * np.sin(theta), -u * np.cos(theta)])
    ankle = knee + np.array([L * np.sin(theta - zeta), -L * np.cos(theta - zeta)])
    return knee, ankle


def jacobian(theta, zeta, u, L):
    """Derivatele parțiale ale poziției gleznei în raport cu (theta, zeta)."""
    c1, s1 = np.cos(theta), np.sin(theta)
    c2, s2 = np.cos(theta - zeta), np.sin(theta - zeta)
    return np.array([[u * c1 + L * c2, -L * c2],
                     [u * s1 + L * s2, -L * s2]])


def det_jacobian(zeta, u, L):
    """det J = u * L * sin(zeta)."""
    return u * L * np.sin(zeta)


def _direction(v):
    """Unghiul vectorului șold->punct, măsurat față de verticala în jos (+ înainte)."""
    return np.arctan2(v[0], -v[1])


def ik_track(theta, zeta, target, u, L, max_iter=40, tol=1e-5):
    """
    Mută piciorul din (theta, zeta) astfel încât glezna să ajungă în `target`
    (față de șold). Întoarce (theta, zeta, guard_used).

    guard_used este True când a fost nevoie de ramura de evitare a singularității.
    """
    target = np.asarray(target, dtype=float)
    reach = (u + L) * 0.9995
    r = np.hypot(*target)
    if r > reach:                       # ținta nu poate fi atinsă -> o aducem pe cercul de atingere
        target = target * reach / r
    guard = False

    for _ in range(max_iter):
        _, p = fk_leg(theta, zeta, u, L)
        e = target - p                  # eroarea: cât mai are glezna până la țintă
        if np.hypot(*e) < tol:
            break

        if abs(np.sin(zeta)) < EPS_SING:
            # --- zonă singulară: incremente predeterminate (cursul C3) ---
            guard = True
            dl = np.hypot(*p) - np.hypot(*target)      # > 0: piciorul e prea lung, îl îndoim
            if abs(dl) < 2e-4:
                dz = 0.0
            else:
                dz = DZ_PRE if dl > 0 else -DZ_PRE
            new_zeta = max(zeta + dz, 0.0)
            dz = new_zeta - zeta
            zeta = new_zeta
            theta += dz / 2.0                          # glezna rămâne sub șold
            _, p = fk_leg(theta, zeta, u, L)
            theta += _direction(target) - _direction(p)  # rotim piciorul spre țintă
            if dz == 0.0:
                break
            continue

        # --- zonă normală: inversa Jacobianului ---
        d = np.linalg.solve(jacobian(theta, zeta, u, L), e)   # J * [d_theta, d_zeta] = e
        n = np.hypot(*d)
        if n > MAX_STEP:
            d *= MAX_STEP / n
        theta += d[0]
        zeta = max(zeta + d[1], 0.0)    # genunchiul nu se îndoaie înapoi

    return theta, zeta, guard
