"""Illustrate explicit force balance and snapshot ownership with NumPy."""

import numpy as np


def force_balance(M, Cv, G, tau_motor, tau_passive):
    """Solve M @ qacc + Cv + G = tau_motor + tau_passive.

    M: (nv, nv), positive definite; force vectors: (nv,), same DOF basis.
    The examples use one rotational DOF (Nm, rad/s², kg m²).
    """
    lhs_bias = Cv + G
    rhs = tau_motor + tau_passive
    qacc = np.linalg.solve(M, rhs - lhs_bias)
    M_qacc = M @ qacc
    lhs = M_qacc + lhs_bias
    return {
        "M_qacc": M_qacc,
        "Cv": Cv,
        "G": G,
        "tau_motor": tau_motor,
        "tau_passive": tau_passive,
        "qacc": qacc,
        "residual": lhs - rhs,
    }


class Recorder:
    """Own copies of fixed-shape snapshots; no physics or plotting."""

    def __init__(self):
        self.time = []
        self.history = {}

    def read(self, time, snapshot):
        self.time.append(time)
        for name, value in snapshot.items():
            self.history.setdefault(name, []).append(np.array(value, copy=True))


if __name__ == "__main__":
    M = np.array([[2.0]])
    Cv = np.array([0.0])
    G = np.array([4.0])
    tau_motor = np.array([9.0])
    tau_passive = np.array([-1.0])
    snapshot = force_balance(M, Cv, G, tau_motor, tau_passive)
    # Independent hand calculation: (9 - 1 - 4) / 2 = 2.
    np.testing.assert_allclose(snapshot["qacc"], [2.0])
    np.testing.assert_allclose(snapshot["residual"], [0.0], atol=1e-12)
    zero = np.zeros(1)
    no_forces = force_balance(M, zero, zero, zero, zero)
    np.testing.assert_allclose(no_forces["qacc"], [0.0])
    recorder = Recorder()
    recorder.read(0.0, snapshot)
    tau_motor[:] = 0.0
    np.testing.assert_allclose(recorder.history["tau_motor"][0], [9.0])
    print("Passed: analytical acceleration, residual, zero force, snapshot ownership")
