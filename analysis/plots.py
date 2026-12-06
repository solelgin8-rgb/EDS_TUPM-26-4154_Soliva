"""Step 6: three+ static graphs (matplotlib) and two animations (Plotly, standalone HTML)."""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")                       # no display needed; safe inside Flask
import matplotlib.pyplot as plt

from . import config as C


def _save(fig, folder, name):
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def make_static(df, st, folder):
    paths = []

    # 1. Histogram. Question: how is nacelle temperature distributed?
    fig, ax = plt.subplots(figsize=(7, 4))
    x = df[C.COL_NACELLE]
    ax.hist(x, bins=np.arange(x.min() - 0.5, x.max() + 1.5, 1), edgecolor="white")
    ax.axvline(x.mean(), color="k", ls="--", label=f"mean {x.mean():.1f}")
    ax.axvline(x.median(), color="r", ls=":", label=f"median {x.median():.1f}")
    ax.set(title="Distribution of nacelle temperature (normal operation)",
           xlabel="Nacelle temperature (degC)", ylabel="Number of 10-min records")
    ax.legend()
    paths.append(_save(fig, folder, "fig1_histogram.png"))

    # 2. Scatter. Question: how does nacelle temp vary with power, across ambient conditions?
    fig, ax = plt.subplots(figsize=(7, 4.5))
    s = df.sample(min(len(df), 8000), random_state=0)
    sc = ax.scatter(s[C.COL_POWER], s[C.COL_NACELLE], c=s[C.COL_AMBIENT], s=6, alpha=0.6, cmap="coolwarm")
    fig.colorbar(sc, ax=ax, label="Ambient temperature (degC)")
    ax.set(title="Nacelle temperature vs grid power, coloured by ambient temperature",
           xlabel="Grid power (fraction of rated power)", ylabel="Nacelle temperature (degC)")
    paths.append(_save(fig, folder, "fig2_scatter.png"))

    # 3. Boxplot. Question: do low-load and high-load periods differ in nacelle temperature?
    fig, ax = plt.subplots(figsize=(5.5, 4.5))
    g = st["group_labels"]
    data = [df.loc[g == k, C.COL_NACELLE] for k in ["low load", "high load"]]
    ax.boxplot(data)   # tick labels set below so it works on old and new matplotlib
    ax.set_xticklabels([f"low load\n(n={len(data[0])})", f"high load\n(n={len(data[1])})"])
    ax.set(title="Nacelle temperature by load group", ylabel="Nacelle temperature (degC)")
    paths.append(_save(fig, folder, "fig3_boxplot.png"))

    # 4. Correlation heatmap (Spearman). Question: which variables move together?
    fig, ax = plt.subplots(figsize=(5, 4.2))
    cols = [C.COL_NACELLE, C.COL_AMBIENT, C.COL_POWER]
    m = df[cols].corr(method="spearman").to_numpy()
    im = ax.imshow(m, vmin=-1, vmax=1, cmap="coolwarm")
    names = ["Nacelle", "Ambient", "Power"]
    ax.set_xticks(range(3), names)
    ax.set_yticks(range(3), names)
    for i in range(3):
        for j in range(3):
            ax.text(j, i, f"{m[i, j]:.2f}", ha="center", va="center")
    fig.colorbar(im, ax=ax, label="Spearman rho")
    ax.set_title("Spearman correlation matrix")
    paths.append(_save(fig, folder, "fig4_heatmap.png"))
    return paths


def _plotly():
    try:
        import plotly.graph_objects as go
        return go
    except ImportError as exc:
        raise ImportError("Plotly is required for animations: pip install plotly") from exc


def make_animations(df, folder):
    go = _plotly()
    os.makedirs(folder, exist_ok=True)
    paths = []

    # Animation 1: time-series reveal (daily means so the file stays small)
    d = (df.set_index(C.COL_TIME)[[C.COL_NACELLE, C.COL_AMBIENT]].resample("D").mean().dropna())
    step = max(1, len(d) // 60)
    ends = list(range(step, len(d) + 1, step))
    if ends[-1] != len(d):
        ends.append(len(d))
    ymin = float(min(d.min())) - 2
    ymax = float(max(d.max())) + 2

    def traces(n):
        return [go.Scatter(x=d.index[:n], y=d[C.COL_NACELLE][:n], name="Nacelle", mode="lines"),
                go.Scatter(x=d.index[:n], y=d[C.COL_AMBIENT][:n], name="Ambient", mode="lines")]

    fig = go.Figure(data=traces(ends[0]),
                    frames=[go.Frame(data=traces(n), name=str(i)) for i, n in enumerate(ends)])
    fig.update_layout(
        title="Daily mean nacelle and ambient temperature, revealed over time",
        xaxis=dict(range=[d.index[0], d.index[-1]], title="Date (dataset time, shifted by whole years)"),
        yaxis=dict(range=[ymin, ymax], title="Temperature (degC)"),
        updatemenus=[dict(type="buttons", x=0.0, y=1.15, buttons=[
            dict(label="Play", method="animate", args=[None, {"frame": {"duration": 120}, "fromcurrent": True}]),
            dict(label="Pause", method="animate", args=[[None], {"frame": {"duration": 0}, "mode": "immediate"}])])])
    p1 = os.path.join(folder, "anim1_timeseries.html")
    fig.write_html(p1, include_plotlyjs="cdn")
    paths.append(p1)

    # Animation 2: nacelle vs power, one frame per month, fixed axes
    months = df[C.COL_TIME].dt.to_period("M")
    labels = sorted(months.unique())
    xr = [float(df[C.COL_POWER].min()), float(df[C.COL_POWER].max())]
    yr = [float(df[C.COL_NACELLE].min()) - 1, float(df[C.COL_NACELLE].max()) + 1]

    def month_trace(m):
        sub = df[months == m]
        sub = sub.sample(min(len(sub), 1200), random_state=0)
        return go.Scatter(x=sub[C.COL_POWER], y=sub[C.COL_NACELLE], mode="markers",
                          marker=dict(size=4, opacity=0.6, color=sub[C.COL_AMBIENT],
                                      colorscale="RdBu_r", cmin=float(df[C.COL_AMBIENT].min()),
                                      cmax=float(df[C.COL_AMBIENT].max()),
                                      colorbar=dict(title="Ambient degC")))

    fig = go.Figure(data=[month_trace(labels[0])],
                    frames=[go.Frame(data=[month_trace(m)], name=str(m)) for m in labels])
    fig.update_layout(
        title="Nacelle temperature vs grid power, one frame per month (colour = ambient)",
        xaxis=dict(range=xr, title="Grid power (fraction of rated power)"),
        yaxis=dict(range=yr, title="Nacelle temperature (degC)"),
        updatemenus=[dict(type="buttons", x=0.0, y=1.15, buttons=[
            dict(label="Play", method="animate", args=[None, {"frame": {"duration": 700}, "fromcurrent": True}]),
            dict(label="Pause", method="animate", args=[[None], {"frame": {"duration": 0}, "mode": "immediate"}])])],
        sliders=[dict(steps=[dict(label=str(m), method="animate",
                                  args=[[str(m)], {"frame": {"duration": 0}, "mode": "immediate"}])
                             for m in labels])])
    p2 = os.path.join(folder, "anim2_scatter_by_month.html")
    fig.write_html(p2, include_plotlyjs="cdn")
    paths.append(p2)
    return paths