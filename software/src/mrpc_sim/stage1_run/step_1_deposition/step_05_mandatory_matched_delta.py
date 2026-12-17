"""Exact lazy K for a certified matched planar source/receiver partition.

This is a structured physical kernel, not a dimensionless identity matrix
or a reconstruction of a delta from an arbitrary coarse finite-cell K.
Only the authenticated matched Tool A binding may integrate it as such.
Explicit matrix access is diagnostic and returns a fresh sparse matrix.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.sparse import diags, vstack

from .deposition_contracts import DepositionError
from .step_01_optional_electric_field import _readonly
from .step_05_mandatory_kernel_projection import _finite, _vector
from .step_05_mandatory_physical_kernel import PlanarPatchLayout, _identifier


@dataclass(frozen=True, eq=False)
class MatchedDeltaKernel:
    """Signed equal-charge pair on one ordered, matched planar partition.

    Store q [C/event], sign, physical area and q/A, not sparse K. The
    receiving layout is lower block followed by upper block. Tool A
    certifies exact layout identity and area against its native binding.
    """
    source: PlanarPatchLayout
    receiver: PlanarPatchLayout
    state_id: str
    charge_C_per_event: np.ndarray
    field_sign: np.ndarray
    _area_m2: np.ndarray
    _density: np.ndarray = field(init=False, repr=False)
    event_basis = "incident_per_gap"
    provenance = "analytic matched delta"
    validity = "certified matched native planar subpatch support"
    component_ids = ("positive_ion", "electron")

    def __post_init__(self):
        if (not isinstance(self.source,PlanarPatchLayout)
                or not isinstance(self.receiver,PlanarPatchLayout)
                or self.source.role!="source" or self.receiver.role!="receiver"
                or self.source.geometry_id!=self.receiver.geometry_id):
            raise DepositionError("matched delta requires physical source/receiver layouts")
        n = len(self.source.patches)
        if len(self.receiver.patches)!=2*n:
            raise DepositionError("matched delta requires two receiving blocks")
        _identifier(self.state_id,"state ID")
        q = _vector(self.charge_C_per_event,n,"effective event charge",nonnegative=True)
        sign = _vector(self.field_sign,n,"field sign")
        area = _vector(self._area_m2,n,"matched source area",nonnegative=True)
        if (np.any(area<=0) or not np.all(np.isin(sign,(-1.,0.,1.)))
                or np.any((sign==0)&(q!=0))):
            raise DepositionError("invalid matched delta charge, sign or area")
        with np.errstate(over="ignore",under="ignore",invalid="ignore"):
            density = _finite(q/area,"matched delta density")
        if np.any((q!=0)&(density==0)):
            raise DepositionError("matched delta density not representable")
        for key,value in (("charge_C_per_event",q),("field_sign",sign),
                          ("_area_m2",area),("_density",density)):
            object.__setattr__(self,key,_readonly(value))

    def _blocks(self, values, component=None):
        pos,neg = self.field_sign>0,self.field_sign<0
        if component is None:
            lo = self.field_sign*values
            return lo,-lo
        if component=="positive_ion":
            return np.where(pos,values,0.),np.where(neg,values,0.)
        if component=="electron":
            return np.where(neg,-values,0.),np.where(pos,-values,0.)
        raise KeyError(component)

    def receiving_charge_blocks_C(self, component=None):
        """Analytical integral of K over the matched physical receiver areas."""
        return self._blocks(self.charge_C_per_event,component)

    def column_charge_C(self, component=None):
        lo,hi = self.receiving_charge_blocks_C(component)
        return _finite(lo+hi,"matched received column charge")

    def _matrix(self, component=None):
        lo,hi = self._blocks(self._density,component)
        return vstack((diags(lo,format="csc"),diags(hi,format="csc")),format="csc")

    @property
    def K_sigma_C_m2_per_event(self):
        return self._matrix()

    def component_matrix(self, name):
        if name not in self.component_ids:
            raise KeyError(name)
        return self._matrix(name)
