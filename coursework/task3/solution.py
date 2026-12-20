"""Site-specific ridge regression with a day-ahead irradiance gap."""
import numpy as np

DAY = 96


def fit(train):
    """Use only the supplied training prefix. Exclude each site's first day."""
    models = {}
    for site, frame in train.groupby("site"):
        df = frame.sort_values("time")
        days = df.time.dt.normalize()
        if not df.time.diff().dropna().dt.total_seconds().eq(900).all() or not (
            df.groupby(days).size().eq(DAY).all() and len(df) >= 2 * DAY
        ):
            raise ValueError(f"{site}: expected consecutive complete days")
        daily = df.groupby(days)[["nwp_ghi", "lmd_ghi"]].mean()
        gap = (daily.nwp_ghi - daily.lmd_ghi.shift(1)) / 1000
        x = df.nwp_ghi.to_numpy()[DAY:] / 1000
        y = (df.power_mw / df.capacity_mw).to_numpy()[DAY:]
        design = np.column_stack((x, x * np.repeat(gap.to_numpy()[1:], DAY)))
        models[site] = np.linalg.solve(design.T @ design + np.eye(2), design.T @ y)
    return models


def predict(models, history, forecast):
    """Return one day's MW in forecast order without updating the model."""
    site = forecast.site.iloc[0]
    if len(forecast) != DAY or len(history) != 7 * DAY:
        raise ValueError("Expected 672 history and 96 forecast rows")
    if not history.site.eq(site).all() or not forecast.site.eq(site).all():
        raise ValueError("A prediction must use a single site")
    yesterday = history.sort_values("time").lmd_ghi.iloc[-DAY:].mean()
    gap = (forecast.nwp_ghi.mean() - yesterday) / 1000
    slope, adjustment = models[site]
    x = forecast.nwp_ghi.to_numpy() / 1000
    power = np.clip(x * (slope + adjustment * gap), 0, 1) * forecast.capacity_mw.to_numpy()
    if not np.isfinite(power).all():
        raise ValueError("Non-finite power forecast")
    return power
