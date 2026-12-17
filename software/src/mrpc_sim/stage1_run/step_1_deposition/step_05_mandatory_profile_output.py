"""Mandatory Stage 05 numerical adapter for retained intrinsic profiles.

Reintegrate the original profile law on the common refinement of the
profile and target source supports, and on the target receiver patches.
This preserves exact Dirac correlation and target-piecewise-constant flux
without reconstructing a singular distribution from a coarse matrix.
Offline single-gap planar scope; no EQS node mapping or runtime binding.
"""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType

import numpy as np
from scipy.sparse import coo_matrix, csc_matrix

from .deposition_contracts import DepositionError
from .step_01_optional_electric_field import _readonly
from .step_03_optional_deposition_profiles import (
    SourceDepositionProfiles, SourceProfileComponent,
)
from .step_04_optional_physical_kernel_assembly import (
    ComponentChargeAccounting, PlanarProfileAssembly, assemble_planar_profiles,
    planar_gap_support,
)
from .step_05_mandatory_kernel_projection import _finite, _vector
from .step_05_mandatory_physical_kernel import (
    PhysicalPlanarKernel, PlanarPatchLayout, RectangularPatch,
    planar_surface_overlap,
)

# Stage 04 continuous quadrature and conservation use a 1e-10 fraction
# tolerance. Allow compounded numerical integration error under subdivision.
_TOL = 5e-10


@dataclass(frozen=True, eq=False)
class ComponentCurrentAccounting:
    """Signed current [A] indexed by target source patch, not receiver."""
    input_A: np.ndarray
    received_A: np.ndarray
    escaped_A: np.ndarray
    unassigned_A: np.ndarray


@dataclass(frozen=True, eq=False)
class PlanarProfileOutput:
    """Offline output on supplied physical target layouts.

    The projected kernel is a cell-pair average for the target source
    reconstruction. Do not project it again as an exact delta. Retain the
    original descriptor assembly for any subsequent retessellation.
    The charge and current ledgers are indexed by target source patch;
    receiver_current_A and component_receiver_current_A by receiver patch.
    """
    kernel: PhysicalPlanarKernel
    charge_accounting: object
    current_accounting: object
    receiver_current_A: np.ndarray
    component_receiver_current_A: object
    target_flux_Hz_m2: np.ndarray
    source_event_rate_Hz: np.ndarray
    original_assembly: PlanarProfileAssembly


def _check(actual, expected, scale, label):
    a = _finite(np.asarray(actual), label)
    b = _finite(np.asarray(expected), label)
    s = _finite(np.asarray(scale), label)
    if np.any(np.abs(a-b) > _TOL*s):
        raise DepositionError(f"{label} failed")


def _source_refinement(original, target):
    """Common intersections, with explicit original/target source indices."""
    patches, old_index, new_index = [], [], []
    for j, b in enumerate(target.patches):
        bx0,bx1,by0,by1 = b.bounds_uv_m
        for i, a in enumerate(original.patches):
            if a.chart != b.chart:
                continue
            ax0,ax1,ay0,ay1 = a.bounds_uv_m
            rect = (max(ax0,bx0),min(ax1,bx1),
                    max(ay0,by0),min(ay1,by1))
            if rect[0]<rect[1] and rect[2]<rect[3]:
                patches.append(RectangularPatch(
                    f"common:{i}:{j}",a.chart,rect))
                old_index.append(i)
                new_index.append(j)
    layout = PlanarPatchLayout(original.geometry_id,"source",tuple(patches))
    return layout,np.asarray(old_index,dtype=int),np.asarray(new_index,dtype=int)


def _column_average(common_area, index, parent_area):
    """W[p,j] = A_common[p]/A_parent[j] on the owning parent column."""
    weights = common_area/parent_area[index]
    return coo_matrix((weights,(np.arange(len(index)),index)),
                      shape=(len(index),len(parent_area))).tocsc()


def project_planar_profile_output(*, domain, assembly, target_source,
                                  target_receiver, target_flux_Hz_m2,
                                  state_id):
    """Descriptor-aware output transfer and flux integration.

    Original and target layouts must have exactly the same physical
    coverage, including receiver identities. Coverage omitted at Stage 04
    remains unassigned; changing physical support requires reassembly
    under an explicit geometry policy, not projection. State identity
    is checked against the declared producing state, not inferred.
    Flux is finite nonnegative SI, piecewise constant per target source.
    Original amplitudes, shape and explicit receiver side are constant
    on each original source patch. No field or polarity is inferred.
    """
    if not isinstance(assembly, PlanarProfileAssembly):
        raise DepositionError("output requires retained intrinsic profile assembly")
    old = assembly.kernel
    profiles = assembly.profiles
    if (not isinstance(state_id,str) or not state_id.strip()
            or old.state_id != state_id):
        raise DepositionError("output state identity differs from producing state")
    if len(profiles.gap_ids)!=1 or profiles.event_basis!="incident_per_gap":
        raise DepositionError("require single-gap per-gap event profiles")
    gap_id = profiles.gap_ids[0]
    support = planar_gap_support(domain,gap_id)
    if old.source.geometry_id != support.geometry_id:
        raise DepositionError("output DOMAIN identity differs from assembly")
    if old.event_basis!=profiles.event_basis:
        raise DepositionError("output event basis differs from profiles")
    # These checks compare physical chart and overlap coverage, not just
    # matching area sums. They also apply on identity transfer.
    planar_surface_overlap(old.source,target_source)
    planar_surface_overlap(old.receiver,target_receiver)
    flux = _vector(target_flux_Hz_m2,len(target_source.patches),
                   "target incident flux",nonnegative=True)

    common, oi, ni = _source_refinement(old.source,target_source)
    common_area = common.area_m2
    W_old = _column_average(common_area,oi,old.source.area_m2)
    W = _column_average(common_area,ni,target_source.area_m2)
    _check(np.asarray(W_old.sum(axis=0)).ravel(),1.,1.,
           "original source coverage")
    _check(np.asarray(W.sum(axis=0)).ravel(),1.,1.,
           "target source coverage")
    coords = []
    for patch in common.patches:
        x0,x1,y0,y1 = patch.bounds_uv_m
        coords.append((x0+.5*(x1-x0),y0+.5*(y1-y0)))
    components, sides = [], {}
    for c in profiles.components:
        q = c.charge_C_per_event.ravel()
        if len(q)!=len(old.source.patches):
            raise DepositionError("original profile/source count differs")
        shapes = tuple(c.profile_at(np.unravel_index(
            int(i),c.charge_C_per_event.shape)).shape for i in oi)
        components.append(SourceProfileComponent(c.component_id,q[oi][None,:],shapes))
        sides[c.component_id] = tuple(assembly.receiver_sides[c.component_id][i]
                                      for i in oi)
    refined = SourceDepositionProfiles(
        coords,profiles.gap_ids,profiles.event_basis,tuple(components))
    result = assemble_planar_profiles(
        domain=domain,gap_id=gap_id,profiles=refined,source=common,
        receiver=target_receiver,receiver_sides=sides,
        provenance=old.provenance,validity=old.validity,state_id=state_id)

    with np.errstate(over="ignore",invalid="ignore"):
        rates = _finite(target_source.area_m2*flux,"target source event rates")
        common_rates = _finite(common_area*flux[ni],"common source event rates")
    _check(np.bincount(ni,weights=common_rates,minlength=len(rates)),
           rates,rates,"source event-rate conservation")
    area = target_receiver.area_m2
    m,n = len(area),len(rates)
    total = csc_matrix((m,n),dtype=float)
    current_total = np.zeros(m)
    mats, charges, currents, receiver_currents = {},{},{},{}
    for c in refined.components:
        name = c.component_id
        ledger = result.accounting[name]
        prior = assembly.accounting[name]
        q_scale = np.asarray(W.T @ np.abs(ledger.input_C_per_event)).ravel()
        old_scale = np.abs(prior.input_C_per_event)
        arrays = (ledger.input_C_per_event,ledger.received_C_per_event,
                  ledger.escaped_C_per_event,ledger.unassigned_C_per_event)
        prior_arrays = (prior.input_C_per_event,prior.received_C_per_event,
                        prior.escaped_C_per_event,prior.unassigned_C_per_event)
        for v, previous in zip(arrays,prior_arrays):
            _check(W_old.T @ v,previous,old_scale,
                   "original species charge conservation after retessellation")
        k_common = result.kernel.component_matrix(name)
        k = _finite((k_common @ W).tocsc(),"projected component density")
        k.eliminate_zeros()
        avg = tuple(_finite(np.asarray(W.T @ v).ravel(),
                            "projected charge ledger") for v in arrays)
        _check(area @ k,avg[1],q_scale,"projected receiver charge")
        _check(avg[1]+avg[2]+avg[3],avg[0],q_scale,"projected species charge balance")
        with np.errstate(over="ignore",invalid="ignore"):
            current = _finite(area*(k @ rates),"projected receiver current")
            direct = _finite(area*(k_common @ common_rates),"common receiver current")
            # A signed component may change sign between original sources.
            # Use absolute contributions, not a nearly cancelled net sum.
            scale = _finite(area*(abs(k_common) @ common_rates),"receiver current scale")
            current_arrays = tuple(_finite(v*rates,"species current ledger") for v in avg)
            current_scale = _finite(q_scale*rates,"species current scale")
        _check(current,direct,scale,"source-flux correlation")
        _check(current_arrays[1]+current_arrays[2]+current_arrays[3],
               current_arrays[0],current_scale,"projected species current balance")
        _check(np.sum(current),np.sum(current_arrays[1]),np.sum(current_scale),
               "receiver/source current balance")
        mats[name] = k
        total = _finite(total+k,"total projected density")
        current_total = _finite(current_total+current,"total receiver current")
        charges[name] = ComponentChargeAccounting(*(_readonly(v) for v in avg))
        currents[name] = ComponentCurrentAccounting(*(_readonly(v) for v in current_arrays))
        receiver_currents[name] = _readonly(current)
    kernel = PhysicalPlanarKernel(
        total,source=target_source,receiver=target_receiver,
        event_basis=old.event_basis,provenance=old.provenance,
        validity=old.validity,state_id=state_id,components=mats)
    return PlanarProfileOutput(
        kernel,MappingProxyType(charges),MappingProxyType(currents),
        _readonly(current_total),MappingProxyType(receiver_currents),
        _readonly(flux),_readonly(rates),assembly)
