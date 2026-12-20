"""Site-specific ridge regression with a day-ahead irradiance gap."""
import numpy as np

DAY = 96
LOOKBACK = 7
DECAY = 0.25
DAMPING = 5.0


def history_gap(forecast_mean, history_means, decay=DECAY, damping=DAMPING):
    """Input in W/m², history in chronological order along the last axis."""
    weights = decay ** np.arange(LOOKBACK - 1, -1, -1)
    reference = np.average(history_means, axis=-1, weights=weights)
    change = np.abs(forecast_mean - history_means[..., -1]) / 1000
    return (forecast_mean - reference) / 1000 / (1 + damping * change)


def fit_ridge(x, y, gap):
    """Fit one common slope and one daily correction on aligned target days."""
    design = np.column_stack((x, x * np.repeat(gap, DAY)))
    return np.linalg.solve(design.T @ design + np.eye(2), design.T @ y)


def fit(train):
    """Use only the supplied training prefix. Exclude each site's first seven target days."""
    models = {}
    for site, frame in train.groupby("site"):
        df = frame.sort_values("time")
        days = df.time.dt.normalize()
        if not df.time.diff().dropna().dt.total_seconds().eq(900).all() or not (
            df.groupby(days).size().eq(DAY).all() and len(df) >= (LOOKBACK + 1) * DAY
        ):
            raise ValueError(f"{site}: expected consecutive complete days")
        daily = df.groupby(days)[["nwp_ghi", "lmd_ghi"]].mean()
        observed = daily.lmd_ghi.to_numpy()
        past = np.lib.stride_tricks.sliding_window_view(observed[:-1], LOOKBACK)
        gap = history_gap(daily.nwp_ghi.to_numpy()[LOOKBACK:], past)
        targets = df.iloc[LOOKBACK * DAY:]
        x = targets.nwp_ghi.to_numpy() / 1000
        y = (targets.power_mw / targets.capacity_mw).to_numpy()
        models[site] = fit_ridge(x, y, gap)
    return models


def predict(models, history, forecast):
    """Return one day's MW in forecast order without updating the model."""
    site = forecast.site.iloc[0]
    if len(forecast) != DAY or len(history) != 7 * DAY:
        raise ValueError("Expected 672 history and 96 forecast rows")
    if not history.site.eq(site).all() or not forecast.site.eq(site).all():
        raise ValueError("A prediction must use a single site")
    observed = history.sort_values("time").lmd_ghi.to_numpy()
    gap = history_gap(forecast.nwp_ghi.mean(), observed.reshape(LOOKBACK, DAY).mean(axis=1))
    slope, adjustment = models[site]
    x = forecast.nwp_ghi.to_numpy() / 1000
    power = np.clip(x * (slope + adjustment * gap), 0, 1) * forecast.capacity_mw.to_numpy()
    if not np.isfinite(power).all():
        raise ValueError("Non-finite power forecast")
    return power
