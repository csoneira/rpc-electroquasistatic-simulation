#!/usr/bin/env python3
"""Jointly fit and visualize the LIP electrode-potential surface V(x, rate)."""
from __future__ import annotations

import argparse
import csv
import html
import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
from scipy.special import expit

from fit_potential_shapes import (
    PAINT_LAYOUTS,
    SETUP_LABELS,
    _fit_rate_models,
    _hyperbolic_shape,
    _read_profiles,
    _score,
)


def _joint_fit(profiles: dict, setup_id: str, shape_coordinate: str = "amplitude") -> dict:
    rates = np.asarray(sorted(rate for candidate, rate in profiles if candidate == setup_id))
    selected = [profiles[(setup_id, float(rate))] for rate in rates]
    initial_shape_fits = [
        _score("hyperbolic", profile["voltage_V"], profile["u"], setup_id)
        for profile in selected
    ]
    initial_amplitudes = np.asarray([fit["parameters"][0] for fit in initial_shape_fits])
    initial_alphas = np.asarray([fit["parameters"][1] for fit in initial_shape_fits])
    if shape_coordinate == "amplitude":
        q_samples = np.log10(initial_amplitudes)
    elif shape_coordinate == "rate":
        q_samples = np.log10(rates)
    else:
        raise ValueError(f"unsupported shape coordinate: {shape_coordinate}")
    q_center = float((q_samples.min() + q_samples.max()) / 2.0)
    q_scale = max(float((q_samples.max() - q_samples.min()) / 2.0), 1e-8)
    normalized_q = (q_samples - q_center) / q_scale
    inverse_softplus = np.log(np.expm1(initial_alphas + 0.9))
    initial_shape_polynomial = np.polyfit(normalized_q, inverse_softplus, 2)

    max_drop = max(float(np.ptp(profile["voltage_V"])) for profile in selected)
    min_rate, max_rate = float(rates.min()), float(rates.max())
    hill_fit = next(
        fit for fit in _fit_rate_models(rates, initial_amplitudes)
        if fit["model"] == "Hill_saturation"
    )
    hill_parameters = hill_fit["parameters"]
    p0 = np.asarray([
        np.log(hill_parameters["A_max_V"]),
        np.log(hill_parameters["rate_half_Hz_cm2"]),
        np.log(hill_parameters["exponent"]),
        *initial_shape_polynomial,
    ])
    lower = np.asarray([
        np.log(max(initial_amplitudes.max(), 1e-12)),
        np.log(min_rate) - 12.0,
        -4.0,
        -5.0, -5.0, -5.0,
    ])
    upper = np.asarray([
        np.log(max(initial_amplitudes.max(), 1e-12)) + 12.0,
        np.log(max_rate) + 12.0,
        4.0,
        5.0, 5.0, 5.0,
    ])
    p0 = np.minimum(np.maximum(p0, lower + 1e-7), upper - 1e-7)
    scales = np.asarray([
        max(float(np.ptp(profile["voltage_V"])), max_drop * 1e-4, 1e-6)
        for profile in selected
    ])

    def evaluate(parameters: np.ndarray, rate: float, u: np.ndarray) -> tuple[float, float, np.ndarray]:
        amplitude_max, rate_half, exponent = (
            np.exp(parameters[0]), np.exp(parameters[1]), np.exp(parameters[2])
        )
        amplitude = amplitude_max * expit(exponent * (np.log(rate) - np.log(rate_half)))
        coordinate = (np.log10(max(float(amplitude), 1e-300))
                      if shape_coordinate == "amplitude" else np.log10(rate))
        t = (coordinate - q_center) / q_scale
        shape_logit = np.polyval(parameters[3:], t)
        alpha = -0.9 + np.logaddexp(0.0, shape_logit)
        shape = _hyperbolic_shape(setup_id, u, float(alpha))
        return float(amplitude), float(alpha), amplitude * shape

    def residual(parameters: np.ndarray) -> np.ndarray:
        parts = []
        for rate, profile, scale in zip(rates, selected, scales):
            _, _, predicted_drop = evaluate(parameters, float(rate), profile["u"])
            observed_drop = profile["nominal_V"] - profile["voltage_V"]
            parts.append((predicted_drop - observed_drop) / scale)
        return np.concatenate(parts)

    fit = least_squares(
        residual, p0, bounds=(lower, upper), x_scale="jac", max_nfev=10000,
        ftol=1e-11, xtol=1e-11, gtol=1e-11,
    )
    per_rate = []
    for rate, profile in zip(rates, selected):
        amplitude, alpha, predicted_drop = evaluate(fit.x, float(rate), profile["u"])
        observed_drop = profile["nominal_V"] - profile["voltage_V"]
        errors = predicted_drop - observed_drop
        scale = max(float(np.ptp(profile["voltage_V"])), max_drop * 1e-4, 1e-6)
        per_rate.append({
            "rate_Hz_cm2": float(rate),
            "amplitude_V": amplitude,
            "alpha": alpha,
            "rmse_V": float(np.sqrt(np.mean(errors**2))),
            "normalized_rmse": float(np.sqrt(np.mean(errors**2)) / scale),
        })
    return {
        "parameters": fit.x,
        "rates": rates,
        "profiles": selected,
        "per_rate": per_rate,
        "cost": float(fit.cost),
        "success": bool(fit.success),
        "message": str(fit.message),
        "q_center": q_center,
        "q_scale": q_scale,
        "shape_coordinate": shape_coordinate,
        "evaluate": evaluate,
    }


def _make_surface_payload(profiles: dict, fits: dict, setups: list[str]) -> dict:
    payload = {}
    for setup_id in setups:
        rates = np.asarray(sorted(rate for candidate, rate in profiles if candidate == setup_id))
        source_profiles = [profiles[(setup_id, float(rate))] for rate in rates]
        x = np.linspace(float(source_profiles[0]["x_mm"][0]),
                        float(source_profiles[0]["x_mm"][-1]), 81)
        observed_drop = []
        fitted_drop = []
        nominal_voltage = []
        for rate, profile in zip(rates, source_profiles):
            nominal_voltage.append(profile["nominal_V"])
            observed = np.interp(x, profile["x_mm"],
                                 profile["nominal_V"] - profile["voltage_V"])
            observed_drop.append(observed.tolist())
            if setup_id in fits:
                u = (x - profile["x_mm"][0]) / (profile["x_mm"][-1] - profile["x_mm"][0])
                fitted_drop.append(fits[setup_id]["evaluate"](
                    fits[setup_id]["parameters"], float(rate), u
                )[2].tolist())
            else:
                fitted_drop.append(np.zeros_like(x).tolist())
        payload[setup_id] = {
            "label": SETUP_LABELS[setup_id],
            "x_mm": x.tolist(),
            "rates": rates.tolist(),
            "nominal_voltage_V": nominal_voltage,
            "observed_drop_V": observed_drop,
            "fitted_drop_V": fitted_drop,
            "has_fit": setup_id in fits,
        }
    return payload


def _write_interactive_surface(path: Path, payload: dict, note: str | None = None,
                               *, drop_label: str = "Vmax(profile) − V (spatial drop)") -> None:
    safe_payload = json.dumps(payload, separators=(",", ":")).replace("</", "<\\/")
    setup_options = "".join(
        f'<option value="{html.escape(key)}">{html.escape(value["label"])}</option>'
        for key, value in payload.items()
    )
    document = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>RPC electrode potential surface</title>
<style>
body{font:15px system-ui,sans-serif;margin:18px;color:#20252b}h1{font-size:1.35rem;margin:0 0 10px}
.bar{display:flex;gap:18px;align-items:center;flex-wrap:wrap;margin-bottom:10px}label{display:flex;gap:7px;align-items:center}
canvas{width:min(100%,1200px);height:720px;border:1px solid #b9c3cc;background:#fbfcfd;touch-action:none}
.hint{color:#4d5964;font-size:.9rem}.key{display:inline-block;width:12px;height:12px;margin:0 5px 0 14px}
</style></head><body><h1>HV electrode potential across position and irradiation rate</h1>
<div class="bar"><label>Electrode layout <select id="layout">__OPTIONS__</select></label>
<label>Vertical quantity <select id="quantity"><option value="drop">__DROP_LABEL__</option><option value="voltage">Potential V</option></select></label>
<label><input id="showData" type="checkbox" checked>Simulation surface</label>
<label><input id="showFit" type="checkbox" checked>Joint fit wireframe</label>
<span><i class="key" style="background:#3878a8"></i>lower displayed value
<i class="key" style="background:#efb366"></i>higher displayed value</span></div>
<canvas id="surface" width="1300" height="760"></canvas>
<p class="hint">__NOTE__</p>
<script>
const DATA=__DATA__;
const canvas=document.getElementById('surface'),ctx=canvas.getContext('2d');
let az=-0.72,el=0.48,zoom=1.0,drag=null;
const colors=['#2c6f9f','#54a9b9','#a8c88a','#e7c46a','#cf7045'];
function color(t){t=Math.max(0,Math.min(.999,t));let i=t*(colors.length-1),j=Math.floor(i),f=i-j;
 const a=colors[j].match(/[0-9a-f]{2}/gi).map(v=>parseInt(v,16)),b=colors[j+1].match(/[0-9a-f]{2}/gi).map(v=>parseInt(v,16));
 return `rgb(${a.map((v,k)=>Math.round(v*(1-f)+b[k]*f)).join(',')})`}
function draw(){const d=DATA[document.getElementById('layout').value],W=canvas.width,H=canvas.height;
 ctx.clearRect(0,0,W,H);const isVoltage=document.getElementById('quantity').value==='voltage';
 const observed=isVoltage?d.observed_drop_V.map((row,j)=>row.map(v=>d.nominal_voltage_V[j]-v)):d.observed_drop_V;
 const fitted=isVoltage?d.fitted_drop_V.map((row,j)=>row.map(v=>d.nominal_voltage_V[j]-v)):d.fitted_drop_V;
 const all=observed.flat(),zmin=isVoltage?Math.min(...all):Math.min(0,...all),zmax=isVoltage?Math.max(...all):Math.max(1,...all),zrange=Math.max(zmax-zmin,1e-9);
 const lr=d.rates.map(Math.log10),r0=lr[0],rs=lr[lr.length-1]-r0||1;
 const project=(ix,ir,z)=>{let x=2*ix-1,y=2*(lr[ir]-r0)/rs-1,v=1.35*(z-zmin)/zrange;
  let a=x*Math.cos(az)-y*Math.sin(az),b=x*Math.sin(az)+y*Math.cos(az);
  let vertical=v*Math.cos(el)-b*Math.sin(el),depth=v*Math.sin(el)+b*Math.cos(el);
  let scale=250*zoom;return [W*.51+scale*a,H*.53-scale*vertical,depth]};
 let polys=[];const nr=d.rates.length,nx=d.x_mm.length;
 if(document.getElementById('showData').checked){for(let j=0;j<nr-1;j++)for(let i=0;i<nx-1;i++){
  const corners=[[i,j],[i+1,j],[i+1,j+1],[i,j+1]];
  for(const tri of [[0,1,2],[0,2,3]]){let pts=tri.map(k=>{let [ii,jj]=corners[k];return project(ii/(nx-1),jj,observed[jj][ii])});
  let mean=pts.reduce((s,p)=>s+p[2],0)/3,z=tri.reduce((s,k)=>{let[ii,jj]=corners[k];return s+observed[jj][ii]},0)/3;
   polys.push({pts,mean,z});}}}
 polys.sort((a,b)=>a.mean-b.mean);for(const p of polys){ctx.beginPath();ctx.moveTo(p.pts[0][0],p.pts[0][1]);for(let k=1;k<p.pts.length;k++)ctx.lineTo(p.pts[k][0],p.pts[k][1]);ctx.closePath();ctx.fillStyle=color((p.z-zmin)/zrange);ctx.globalAlpha=.78;ctx.fill();ctx.globalAlpha=1;ctx.strokeStyle='rgba(45,65,80,.16)';ctx.lineWidth=.55;ctx.stroke()}
 if(document.getElementById('showFit').checked&&d.has_fit){ctx.strokeStyle='#a33e22';ctx.lineWidth=2.3;
  for(let j=0;j<nr;j++){ctx.beginPath();fitted[j].forEach((z,i)=>{let p=project(i/(nx-1),j,z);i?ctx.lineTo(p[0],p[1]):ctx.moveTo(p[0],p[1])});ctx.stroke()}
  for(let i=0;i<nx;i+=4){ctx.beginPath();for(let j=0;j<nr;j++){let p=project(i/(nx-1),j,fitted[j][i]);j?ctx.lineTo(p[0],p[1]):ctx.moveTo(p[0],p[1])}ctx.stroke()}}
 // draw projected coordinate axes and labels
 let o=project(0,0,zmin),px=project(1,0,zmin),pr=project(0,nr-1,zmin),pz=project(0,0,zmax);
 ctx.strokeStyle='#28343d';ctx.lineWidth=2;for(const p of [px,pr,pz]){ctx.beginPath();ctx.moveTo(o[0],o[1]);ctx.lineTo(p[0],p[1]);ctx.stroke()}
 ctx.fillStyle='#20252b';ctx.font='17px system-ui';ctx.fillText('x [mm]',px[0]-10,px[1]+25);ctx.fillText('irradiation rate [Hz/cm²]',pr[0]-110,pr[1]+32);ctx.fillText(isVoltage?'V [V]':'ΔV [V]',pz[0]-48,pz[1]-12);
 ctx.font='14px system-ui';ctx.fillText(d.label,26,30);ctx.fillText(`${d.rates[0]} to ${d.rates[nr-1]} Hz/cm²`,26,52);
}
document.getElementById('layout').onchange=draw;document.getElementById('quantity').onchange=draw;document.getElementById('showData').onchange=draw;document.getElementById('showFit').onchange=draw;
canvas.onpointerdown=e=>{drag=[e.clientX,e.clientY];canvas.setPointerCapture(e.pointerId)};
canvas.onpointermove=e=>{if(!drag)return;az+=(e.clientX-drag[0])*.008;el=Math.max(-1.2,Math.min(1.2,el+(e.clientY-drag[1])*.008));drag=[e.clientX,e.clientY];draw()};
canvas.onpointerup=()=>drag=null;canvas.onwheel=e=>{e.preventDefault();zoom=Math.max(.45,Math.min(2.8,zoom*(e.deltaY<0?1.08:.92)));draw()};draw();
</script></body></html>'''
    note = note or (
        "The default vertical axis is ΔV = V<sub>max,profile</sub> − V, a spatial drop relative to each profile maximum; "
        "select Potential V to see absolute voltage. Drag to rotate; scroll to zoom. "
        "The joint model fit uses all positions and rates together. Paint resistivity "
        "is fixed at 5 MΩ/□ in this scan."
    )
    document = (document.replace("__OPTIONS__", setup_options)
                .replace("__DATA__", safe_payload)
                .replace("__DROP_LABEL__", html.escape(drop_label))
                .replace("__NOTE__", note))
    path.write_text(document, encoding="utf-8")


def analyze(profiles_csv: Path, output_dir: Path) -> tuple[Path, Path]:
    profiles = _read_profiles(profiles_csv)
    setups = [setup for setup in PAINT_LAYOUTS if any(key[0] == setup for key in profiles)]
    candidates = {
        (setup, coordinate): _joint_fit(profiles, setup, coordinate)
        for setup in setups for coordinate in ("amplitude", "rate")
    }
    fits = {}
    for setup in setups:
        models = [candidates[(setup, coordinate)] for coordinate in ("amplitude", "rate")]
        fits[setup] = min(
            models,
            key=lambda result: np.median([
                item["normalized_rmse"] for item in result["per_rate"]
            ]),
        )
    rows = []
    summary_rows = []
    for (setup, coordinate), result in candidates.items():
        p = result["parameters"]
        normalized_median = float(np.median([
            item["normalized_rmse"] for item in result["per_rate"]
        ]))
        absolute_median = float(np.median([
            item["rmse_V"] for item in result["per_rate"]
        ]))
        summary_rows.append({
            "setup_id": setup,
            "shape_coordinate": coordinate,
            "selected_for_surface": result is fits[setup],
            "median_profile_normalized_rmse": normalized_median,
            "median_profile_rmse_V": absolute_median,
            "Amax_V": float(np.exp(p[0])),
            "rate_half_Hz_cm2": float(np.exp(p[1])),
            "rate_exponent": float(np.exp(p[2])),
            "shape_quadratic_coefficient_normalized": float(p[3]),
            "shape_linear_coefficient_normalized": float(p[4]),
            "shape_intercept_normalized": float(p[5]),
            "log10_coordinate_center": result["q_center"],
            "log10_coordinate_scale": result["q_scale"],
        })
        for rate_result in result["per_rate"]:
            rows.append({
                "setup_id": setup,
                "rate_Hz_cm2": rate_result["rate_Hz_cm2"],
                "shape_coordinate": coordinate,
                "selected_for_surface": result is fits[setup],
                "Amax_V": float(np.exp(p[0])),
                "rate_half_Hz_cm2": float(np.exp(p[1])),
                "rate_exponent": float(np.exp(p[2])),
                "shape_coordinate_quadratic_coefficient_normalized": float(p[3]),
                "shape_coordinate_linear_coefficient_normalized": float(p[4]),
                "shape_coordinate_intercept_normalized": float(p[5]),
                "log10_shape_coordinate_center": result["q_center"],
                "log10_shape_coordinate_scale": result["q_scale"],
                "amplitude_V": rate_result["amplitude_V"],
                "alpha": rate_result["alpha"],
                "profile_rmse_V": rate_result["rmse_V"],
                "profile_normalized_rmse": rate_result["normalized_rmse"],
                "joint_optimizer_success": result["success"],
            })
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "potential_joint_surface_fit.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    summary_path = output_dir / "potential_joint_surface_model_comparison.csv"
    with summary_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary_rows[0]))
        writer.writeheader()
        writer.writerows(summary_rows)

    all_setups = [setup for setup in SETUP_LABELS if any(key[0] == setup for key in profiles)]
    payload = _make_surface_payload(profiles, fits, all_setups)
    html_path = output_dir / "potential_voltage_rate_surface.html"
    _write_interactive_surface(html_path, payload)
    return csv_path, summary_path, html_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profiles_csv", type=Path, help="HV-electrode potential profile CSV")
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    out = args.output_dir or args.profiles_csv.resolve().parent
    for output in analyze(args.profiles_csv.resolve(), out.resolve()):
        print(output)


if __name__ == "__main__":
    main()
