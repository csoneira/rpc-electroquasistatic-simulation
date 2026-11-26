# HV source and feed model

## Physical interpretation

The commanded source voltage, the voltage at the source output terminals, and
the voltage across an RPC electrode stack are different quantities.

When a powered supply is set to a finite voltage with its output disconnected,
the voltage can be present between the supply terminals while essentially no
steady current flows. The disconnected detector does not acquire the source
voltage. If it began uncharged, it remains approximately uncharged; if it had
an existing electrical state, an open switch does not erase that state. Small
parasitic capacitive coupling can produce a transient, but it is distinct from
a closed conductive charging path.

When the circuit is closed, current flows through the feed and the detector
load. The current and transient voltage drops depend on source output
impedance, current limiting, any series protection resistor, feed resistance
and capacitance, contact impedance, and the RPC's distributed EQS response.
The source voltage remains finite. A divergent detector potential is not a
physical consequence of an open-circuit HV supply.

## Circuit representation

For an idealized supply, prescribe a finite source voltage $V_s(t)$ between its
output terminals. Keep the detector connected only through the configured
feed path. This is equivalent to an ideal voltage source at the source side;
it does not impose the detector electrode voltage directly. An open switch
disconnects the source terminals from the detector. Closing the switch restores
the conductive path and starts charging.

If supply droop, current limiting, or protection components matter to the
question, represent them explicitly. A first model can use a Thevenin source
with series output resistance $R_s$, followed by any physical ballast resistor
and lead impedance. A finite switch ramp or a supply output capacitance can be
added when supported by hardware information. These are ordinary circuit
elements coupled to the spatial EQS network, not numerical constraints used to
force a desired detector voltage.

```text
                 source/feed circuit                       detector
  Vs(t) ── Rsource ── Rseries ── switch ── lead/contact ── RPC EQS load
     └──────────────────── return path ─────────────────────────────┘
```

For a spatially resolved feed, the lead, insulation, and contact geometry
contribute their permittivity and conductivity to the EQS domain. The source
itself may remain a lumped circuit element. The source terminal potential is
not the same as an electrode potential when finite impedance lies between
them.

## Current implementation boundary

The present `hv_feed` abstraction prescribes voltage at two source terminal
nodes and represents the feed route with finite-conductivity material regions
and dielectric insulation. The source electronics, internal output impedance,
series protection resistor, switch dynamics, and parasitic cable capacitance
are not inferred automatically. They are omitted unless added as explicit
physical circuit inputs.

Three-dimensional feed results require the actual conductive path, terminal
plane, contact region, and insulating volume to be represented by the mesh.
The physical dimensions of these features must remain independent of mesh
spacing. Mesh refinement may improve their numerical representation, but must
not change the configured wire or contact dimensions. A material-map check
should confirm a continuous conductor from each source terminal to its
intended electrode and confirm that the two branches remain electrically
separate. A source voltage prescribed at an isolated mesh node is not evidence
that the RPC is connected to the supply.

The no-feed direct-bias case is a different boundary-value problem: it
prescribes potentials on detector electrode boundaries. It is useful for
isolating the passive RPC response, but it should not be described as the
charging transient of an external source connected through wires.

## Reporting requirements

For a source-fed calculation, report the source command, terminal voltages,
switch state, source and series impedances, lead/contact dimensions and
materials, insulation properties, and mesh resolution. Record source reaction
current and electrode potentials separately. If a component is idealized or
omitted, state that explicitly. For an open-circuit test, report the source
terminal voltage and detector state as separate observables.
