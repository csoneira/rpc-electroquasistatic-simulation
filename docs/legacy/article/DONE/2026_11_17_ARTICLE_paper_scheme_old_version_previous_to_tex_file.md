Title: 
Modelling multigap resistive plate chambers under different spacer confgurations and irradiation regimes

Abstract:
We present a simulation tool for determining the multigap Resistive Plate Chamber nominal electric field under different irradiation conditions and applied voltages. The tool makes use of the electroquasiestatic formulation for the Maxwell equations and admits different materials, as well as heterogeneous spacer distributions.

We validate the code comparing its results to: 1. DC model prediction, 2. established montecarlo (lippman-riegler), 3. experimental cases (Carboni and Abbrescia). Then we use it to predict some cases of interest, for example the microgaps behaviour and to study the relaxation times of a certain electrode according to the HV, Flux, and electrical properties.

Finally, as a case of interest, it is shown that under high irradiation conditions the staggered spacer distribution generates strong electric field discrepancies, making it unsuitable for stable operation.


Introduction:

The problem:
the nominal field defines the efficiency point in the eff vs HV curve, but most importantly, from the estability of the electric field it comes the great timing capabilities of RPCs. The efficiency could be still in plateau if the reduction of the electric field is not so strong under irradiation so that we exit the plateau, but for the timing there is no shorcut.

state of the art RPC applications involve high rate experiments (cite CBM and Mariana's), where RPCs are brought by its rate limits due to the charge deposition in the electrodes and the consequent relaxation. Inner electrical effects inside of the RPCs are strongly in play in these regimes of use. And those effects need to be understood, as well as investigated in case there might be unexpected ones.


The state of the art:
2012 Diego Gonzalez said in the RPC Conference that this work had to be performed for 3D, heterogeneous cases. Until now, it has been performed, but only for homogenous cases for analytical treatment or simplified models of the electric physical system.

No one did this simulation with different patterns of spacers, but everyone is trying to use different patterns of spacers in real experimental cases. It is then needed to understand, under high irradiation conditions, how this varied distribution of spacers might affect the bulk currents inside of the RPC electrodes and hence which effect this might have on the electric field inside of the gap.

Our solution: a 3D EQS solver for arbitrary MRPC geometries for the slow timescale regime.

Main approximation of the model:
We are not trying to model the avalanche because it depends on too many things, it's overcomplicated and totally out of the scope of this work. But the code admits modularly a treatment of the avalanche in a microphysical fashion. Simulations that claim to be comprehensive such as Liu are still using an extremely simplified, non-space charge avalanche model. Simulation that uses montecarlo methods such as riegler dont even simulate the avalanche, but use a tabulated charge closure and they apply it as LUT in their montecarlo of deposited charge effect.

The timescales discussion: we are choosing the slow timescale: the avalanche in these slow regime is never seen as avalanche, but as deposited charge. USE THE JUSTIFICATION ALREADY DISCUSSED IN THE CODE that this makes sense.


The matematical model itself:
From Maxwell to the nodal equation, using the approximations discussed. This is the usual approach, but globally. This will be fully nodal, admiting heterogeneities.

Discuss the creation of the I_dep term. Discuss the matrix formalism. This is indeed new and original, and admits easily coupling any external model.


The numerical considerations:
Definition of the WORLD according to electrical properties only: eps and sigma. Non-uniform meshing, optimizations.


Validation:
1. Passive, no avalanche case. Charge time.
2. Analytical and numerical validation (Lippman):
2.1. DC model: avalanche with q = cte
2.2. Montecarlo comparison with q(E) given by Lippman Riegler. Note that their montecarlo spreads the amount of charge that they obtain in another simulation, so it's not that they are so truly precise. Also out approach counts with the advantage that it is not treating differently the cahrge in the surface, when they kinda have to do it, spreading the charges according to an exponential factor.
3. Experimental validation
3.1. Carboni: replicate tendencies in the limit
3.2. Abbrescia: predict correctly the voltage fall. The DC model already predicts this correctly, so indeed if our method works for the DC model it will work for this. But in any case its a great comparison to have.

¿The resisitve paint silver cross? As a validation.

Cases of interest:
1. Fishing line: not only the increment of the field in the lower parts, but also the shadow in the surroundings. Comparison with disk spacers.
2. Microgaps
3. Real RPCs for different regimes
3.1. Santonico-Cardarelli RPC
3.2. miniTRASGO. A good ocasion to cite.
3.3. MARQ TOF
3.4. DFH

High rate stagging of spacers (for DFH design):
1. Correct the claim of TOMIDA that the staggering helps avoiding the perturbations of the electric field: this is not true in any rate regime by pure electrostatics.
2. Show how can an imperfection of 1 mm in the setting of spacers affect the field.
3. Show how much the field can be perturbed in the high rate regime in the equilibrium for staggering spacers.

Future work:
Implementation crossed with avalanche montecarlo generators
Implementation with any other charge closure generator
Dependency of electrical properties with the frequency of the events (spectral analysis), though it would require slightly different formalism.
Electrical properties dependant on T, very easy to change.
Introduce a thin layer of deposition in the spacers, for example, that could increase the conductivity. This was the reason why in the beginning at LIP they didnt want to use right angle spacers.


Conclusions:

