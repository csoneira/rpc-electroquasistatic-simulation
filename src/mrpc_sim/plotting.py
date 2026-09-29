from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from matplotlib.patches import Rectangle


def _case_labels():
    return {
        "lowR_cos": "Low-R + cosmic",
        "lowR_hi": "Low-R + 10 kHz/cm²",
        "highR_cos": "Float glass + cosmic",
        "highR_hi": "Float glass + 10 kHz/cm²",
    }


def plot_local_field_maps(profile_csv, outdir, cfg):
    df = pd.read_csv(profile_csv)
    outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    g = cfg["geometry"]
    n_gaps = int(g["n_gaps"]); n_plates = n_gaps + 1
    gap_mm = float(g["gap_mm"]); glass_mm = float(g["glass_thickness_mm"])
    spacer_mm = float(g["spacer_width_mm"]); Lx = float(g["domain_mm"])
    E0 = float(cfg["electrical"]["voltage_per_gap_V"]) / (gap_mm * 1e-3) / 1e5
    plate_bottoms = np.array([p * (gap_mm + glass_mm) for p in range(n_plates)])
    gap_bottoms = plate_bottoms[:-1] + glass_mm
    center = Lx / 2
    stagger = {i+1:[center + float(v)] for i,v in enumerate(g["stagger_offsets_mm"])}
    aligned = {i+1:[center + float(g["aligned_offset_mm"])] for i in range(n_gaps)}
    labels = _case_labels()

    for case, label in labels.items():
        cdf = df[df.case == case]
        active = cdf.loc[~cdf.is_spacer, "E_kVcm"].to_numpy()
        data_min, data_max = float(active.min()), float(active.max())
        halfspan = max(abs(data_min-E0), abs(data_max-E0))
        vmin, vmax = E0-halfspan, E0+halfspan
        norm = TwoSlopeNorm(vmin=vmin, vcenter=E0, vmax=vmax)

        fig, axes = plt.subplots(1,2,figsize=(13,4.2),sharex=True,sharey=True)
        fig.subplots_adjust(left=0.06,right=0.79,bottom=0.15,top=0.84,wspace=0.16)
        pcm = None
        for ax, layout in zip(axes,("staggered","aligned")):
            sub = cdf[cdf.layout == layout]
            for gap_idx in range(1,n_gaps+1):
                d = sub[sub.gap == gap_idx].sort_values("x_mm")
                centers=d.x_mm.to_numpy(); widths=d.dx_mm.to_numpy(); vals=d.E_kVcm.to_numpy(); mask=d.is_spacer.to_numpy(bool)
                x_edges=np.r_[centers[0]-widths[0]/2, centers+widths/2]
                z0=gap_bottoms[gap_idx-1]; z1=z0+gap_mm
                Z=np.ma.array(vals[np.newaxis,:], mask=mask[np.newaxis,:])
                pcm=ax.pcolormesh(x_edges,[z0,z1],Z,shading="flat",cmap="seismic",norm=norm,zorder=1)
            for p in range(n_plates):
                ax.add_patch(Rectangle((0,plate_bottoms[p]),Lx,glass_mm,facecolor="0.82",edgecolor="0.45",linewidth=0.6,zorder=2))
            positions=stagger if layout=="staggered" else aligned
            for gap_idx in range(1,n_gaps+1):
                z0=gap_bottoms[gap_idx-1]
                for xc in positions[gap_idx]:
                    ax.add_patch(Rectangle((xc-spacer_mm/2,z0),spacer_mm,gap_mm,facecolor="0.30",edgecolor="0.15",linewidth=0.6,zorder=3))
            if cfg["plotting"]["equal_aspect"]:
                ax.set_aspect("equal", adjustable="box")
            else:
                ax.set_aspect("auto")
            ax.grid(True,alpha=0.18); ax.set_title(layout.capitalize()); ax.set_xlabel("x [mm]"); ax.set_ylabel("z [mm]")
            ax.set_xlim(0,Lx); ax.set_ylim(0,plate_bottoms[-1]+glass_mm)

        ticks=np.linspace(vmin,vmax,7); ticks[3]=E0
        cax1=fig.add_axes([0.815,0.18,0.020,0.64]); cb1=fig.colorbar(pcm,cax=cax1,ticks=ticks); cb1.set_label("Local |E| [kV/cm]")
        cax2=fig.add_axes([0.900,0.18,0.020,0.64]); cb2=fig.colorbar(pcm,cax=cax2,ticks=ticks); cb2.set_label(r"$100,(|E|/E_0-1)$")
        cb2.ax.set_yticklabels([f"{100*(t/E0-1):+.3g}%" for t in ticks])
        if cfg["plotting"].get("mark_actual_minmax", True):
            for cax in (cax1,cax2):
                cax.axhline(data_min,color="black",linestyle="--",linewidth=0.9)
                cax.axhline(data_max,color="black",linestyle="--",linewidth=0.9)
        fig.suptitle(label)
        fig.savefig(outdir / f"{case}_local_field.png",dpi=220,facecolor="white",bbox_inches="tight")
        plt.close(fig)


def plot_mean_profiles(profile_csv, outdir, cfg):
    df=pd.read_csv(profile_csv); outdir=Path(outdir); outdir.mkdir(parents=True,exist_ok=True)
    labels=_case_labels(); E0=float(cfg["electrical"]["voltage_per_gap_V"])/(float(cfg["geometry"]["gap_mm"])*1e-3)/1e5
    case_order=["lowR_cos","lowR_hi","highR_cos","highR_hi"]
    fig,axes=plt.subplots(4,2,figsize=(12.5,11.5),sharex=True)
    for row,case in enumerate(case_order):
        for col,layout in enumerate(("staggered","aligned")):
            ax=axes[row,col]
            s=df[(df.case==case)&(df.layout==layout)&(df.gap==1)].sort_values("x_mm")
            ax.plot(s.x_mm,s.mean_E_over_gaps_kVcm,linestyle="--",alpha=0.5,marker="o",markersize=2.5,markevery=max(1,len(s)//80))
            ax.axhline(E0,linestyle=":",linewidth=1.2); ax.grid(True,alpha=0.28)
            ax.set_title(f"{labels[case]} — {layout.capitalize()}"); ax.set_ylabel("Mean |E| [kV/cm]")
            if row==3: ax.set_xlabel("x [mm]")
    fig.tight_layout(); fig.savefig(outdir/"mean_field_vs_x_4x2.png",dpi=220,bbox_inches="tight"); plt.close(fig)

    fig,axes=plt.subplots(4,2,figsize=(12.5,11.5),sharex=True)
    for row,case in enumerate(case_order):
        for col,layout in enumerate(("staggered","aligned")):
            ax=axes[row,col]
            s=df[(df.case==case)&(df.layout==layout)&(df.gap==1)].sort_values("x_mm")
            ax.plot(s.x_mm,s.mean_reduced_deviation_percent,linestyle="--",alpha=0.5,marker="o",markersize=2.5,markevery=max(1,len(s)//80))
            ax.axhline(0,linestyle=":",linewidth=1.2); ax.grid(True,alpha=0.28)
            ax.set_title(f"{labels[case]} — {layout.capitalize()}"); ax.set_ylabel(r"$100(langle|E|angle/E_0-1)$ [%]")
            if row==3: ax.set_xlabel("x [mm]")
    fig.tight_layout(); fig.savefig(outdir/"mean_reduced_field_vs_x_4x2.png",dpi=220,bbox_inches="tight"); plt.close(fig)


def plot_efficiency(profile_csv, outdir):
    df=pd.read_csv(profile_csv); outdir=Path(outdir); outdir.mkdir(parents=True,exist_ok=True)
    labels=_case_labels(); case_order=["lowR_cos","lowR_hi","highR_cos","highR_hi"]
    fig,axes=plt.subplots(4,2,figsize=(12.5,11.5),sharex=True,sharey=True)
    for row,case in enumerate(case_order):
        for col,layout in enumerate(("staggered","aligned")):
            ax=axes[row,col]
            s=df[(df.case==case)&(df.layout==layout)&(df.gap==1)].sort_values("x_mm")
            ax.plot(s.x_mm,s.efficiency,linestyle="--",alpha=0.5,marker="o",markersize=2.5,markevery=max(1,len(s)//80))
            ax.grid(True,alpha=0.28); ax.set_ylim(-0.02,1.02)
            ax.set_title(f"{labels[case]} — {layout.capitalize()}"); ax.set_ylabel("Efficiency")
            if row==3: ax.set_xlabel("x [mm]")
    fig.tight_layout(); fig.savefig(outdir/"efficiency_vs_x_4x2.png",dpi=220,bbox_inches="tight"); plt.close(fig)


def plot_time_history(history_csv, outdir):
    df=pd.read_csv(history_csv); outdir=Path(outdir); outdir.mkdir(parents=True,exist_ok=True)
    for quantity,ylabel,name in [
        ("mean_active_E_kVcm","Mean |E| [kV/cm]","mean_field_vs_time.png"),
        ("mean_abs_j_nAcm2","Mean |j| [nA/cm²/gap]","mean_current_vs_time.png")]:
        fig,ax=plt.subplots(figsize=(10.5,5.2))
        for (case,layout),s in df.groupby(["case","layout"]):
            s=s.sort_values("time_s"); t=np.where(s.time_s.to_numpy()==0,1e-6,s.time_s)
            ax.semilogx(t,s[quantity],linestyle="None",marker="o",markersize=4,label=f"{case}/{layout}")
        ax.grid(True,alpha=0.28); ax.set_xlabel("time [s]"); ax.set_ylabel(ylabel); ax.legend(fontsize=7,ncol=2)
        fig.tight_layout(); fig.savefig(outdir/name,dpi=220,bbox_inches="tight"); plt.close(fig)
