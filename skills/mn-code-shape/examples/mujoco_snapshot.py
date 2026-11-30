"""Illustrative MuJoCo extraction for ordinary rigid-body models.

Call after mj_forward and before integration. Scratch must be separate MjData
for this model. Intended for simple models without custom callbacks, plugins,
changing mocap or other extra position-stage inputs. Verify installed APIs and
extend state copying for other models. Does not replace a full recorder.
"""

import mujoco
import numpy as np


def constraint_force(model, data, types):
    """Return J.T @ f for selected active constraint rows, shape (nv,)."""
    result = np.zeros(model.nv)
    if data.nefc:
        force = data.efc_force[:data.nefc].copy()
        force[~np.isin(data.efc_type[:data.nefc], types)] = 0.0
        mujoco.mj_mulJacTVec(model, data, result, force)
    return result


def read_dynamics(model, data, scratch):
    """Read live fields and derive force balance; mutate only scratch."""
    if scratch is data:
        raise ValueError("scratch must not be live simulation data")

    # Rigid-body terms: M @ qacc + Cv + G.
    qacc = data.qacc.copy()
    M_qacc = np.zeros(model.nv)
    mujoco.mj_mulM(model, data, M_qacc, qacc)
    qfrc_bias = data.qfrc_bias.copy()
    scratch.qpos[:] = data.qpos
    scratch.qvel[:] = 0.0
    mujoco.mj_fwdPosition(model, scratch)
    mujoco.mj_fwdVelocity(model, scratch)
    G = scratch.qfrc_bias.copy()
    Cv = qfrc_bias - G

    # Commands and native force totals.
    ctrl = data.ctrl.copy()
    actuator_force = data.actuator_force.copy()
    qfrc_actuator = data.qfrc_actuator.copy()
    qfrc_passive = data.qfrc_passive.copy()
    qfrc_applied = data.qfrc_applied.copy()
    qfrc_constraint = data.qfrc_constraint.copy()
    qfrc_smooth = data.qfrc_smooth.copy()

    # Cartesian body wrench -> generalized force, at body COM.
    qfrc_xfrc = np.zeros(model.nv)
    for body_id in range(1, model.nbody):
        wrench = data.xfrc_applied[body_id]
        if np.any(wrench):
            mujoco.mj_applyFT(model, data, wrench[:3], wrench[3:],
                              data.xipos[body_id], body_id, qfrc_xfrc)

    # Constraint subterms: J.T @ f for each physical category.
    C = mujoco.mjtConstraint
    contact_types = (C.mjCNSTR_CONTACT_FRICTIONLESS,
                     C.mjCNSTR_CONTACT_PYRAMIDAL, C.mjCNSTR_CONTACT_ELLIPTIC)
    friction_types = (C.mjCNSTR_FRICTION_DOF, C.mjCNSTR_FRICTION_TENDON)
    limit_types = (C.mjCNSTR_LIMIT_JOINT, C.mjCNSTR_LIMIT_TENDON)
    equality_types = (C.mjCNSTR_EQUALITY,)
    known_types = contact_types + friction_types + limit_types + equality_types
    if not np.all(np.isin(data.efc_type[:data.nefc], known_types)):
        raise ValueError("unrecognized active constraint type")
    contact = constraint_force(model, data, contact_types)
    frictionloss = constraint_force(model, data, friction_types)
    limit = constraint_force(model, data, limit_types)
    equality = constraint_force(model, data, equality_types)

    lhs = M_qacc + Cv + G
    rhs = qfrc_actuator + qfrc_passive + qfrc_applied + qfrc_xfrc + qfrc_constraint
    eom_residual = lhs - rhs
    constraint_residual = qfrc_constraint - (contact + frictionloss + limit + equality)
    smooth_residual = qfrc_smooth - (
        qfrc_actuator + qfrc_passive + qfrc_applied + qfrc_xfrc - qfrc_bias
    )
    return {
        "qpos": data.qpos.copy(),
        "qvel": data.qvel.copy(),
        "qacc": qacc,
        "M_qacc": M_qacc,
        "qfrc_bias": qfrc_bias,
        "G": G,
        "Cv": Cv,
        "ctrl": ctrl,
        "actuator_force": actuator_force,
        "qfrc_actuator": qfrc_actuator,
        "qfrc_passive": qfrc_passive,
        "qfrc_applied": qfrc_applied,
        "qfrc_xfrc": qfrc_xfrc,
        "qfrc_constraint": qfrc_constraint,
        "qfrc_constraint_contact": contact,
        "qfrc_constraint_frictionloss": frictionloss,
        "qfrc_constraint_limit": limit,
        "qfrc_constraint_equality": equality,
        "qfrc_smooth": qfrc_smooth,
        "qacc_smooth": data.qacc_smooth.copy(),
        "lhs": lhs,
        "rhs": rhs,
        "eom_residual": eom_residual,
        "constraint_residual": constraint_residual,
        "smooth_residual": smooth_residual,
    }
