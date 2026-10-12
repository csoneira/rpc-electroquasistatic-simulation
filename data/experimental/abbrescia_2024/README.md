# Abbrescia et al. 2024 ECOGas@GIF++ validation data

Classification: **external experimental data**. These files are consumed only
by analysis/validation code through `mrpc_analysis.external_data`; they are not
production simulation inputs. Machine-readable provenance, quantities and
units are declared in `metadata.json`.

Target publication: M. Abbrescia et al., *High-rate tests on resistive plate chambers operated with eco-friendly gas mixtures*, Eur. Phys. J. C 84, 300 (2024), DOI 10.1140/epjc/s10052-024-12545-8.

Current target: Fig. 12, left panel, ALICE single-gap RPC, standard gas mixture, ABS = 0, 10 and 2.2.

Files:

- `fig12_alice_std_efficiency.csv`: user-digitized efficiency versus the published corrected `HV_gas` coordinate.
- `fig12_alice_std_current_raw.csv`: user-digitized current-curve points. The second ordinate was initially read in image/display-axis coordinates, not physical current units; raw values are preserved unchanged.
- `fig12_current_axis_calibration.csv`: three user-supplied calibration pairs mapping the raw image ordinate to current density in `uA/cm2`.

The analysis script fits a linear calibration to the three axis-reference points and writes calibrated current densities into the validation results directory. It does not overwrite the raw digitization.

The third current series supplied without an explicit label in chat is interpreted as ABS = 2.2 because it follows the previously supplied ABS = 0 and ABS = 10 series and has the expected highest-current ordering. If later information contradicts that assignment, update the CSV rather than silently changing the analysis.

Fig. 12 is already plotted against `HV_gas = HV_eff - R I`. Therefore this data alone audits the experimental RI correction and curve collapse; it is not yet an independent validation of the repository charge-deposition closure. For that, the next high-value input is an independent irradiation/event-rate measurement such as the ALICE STD points from Fig. 14 (gamma cluster rate versus dose/ABS), which can be combined with the measured current to constrain `q_dep(E)`.
