"""Metrics on the visible, undemosaiced Bayer mosaic."""
import numpy as np


SAME = [(y, x) for y in (-2, 0, 2) for x in (-2, 0, 2) if y or x]
CROSS = [(y, x) for y, x in SAME if not (y and x)] + [
    (y, x) for y in (-1, 1) for x in (-1, 1)
]


def topology(image, phase, offsets, threshold):
    y, x = phase
    h, w = image.shape
    y, x = y + 2, x + 2
    center = image[y:h-2:2, x:w-2:2]
    maximum = np.maximum.reduce([
        image[y+dy:h-2+dy:2, x+dx:w-2+dx:2] for dy, dx in offsets
    ])
    eligible = center >= threshold
    count = int(eligible.sum())
    equal = int(np.count_nonzero(eligible & (center == maximum)))
    above = int(np.count_nonzero(eligible & (center > maximum)))
    return dict(n=count, equal=equal, above=above,
                equal_rate=equal/count if count else None,
                above_rate=above/count if count else None)


def correlation(first, second):
    a = first.astype(float) - first.mean()
    b = second.astype(float) - second.mean()
    denominator = np.linalg.norm(a) * np.linalg.norm(b)
    return float(np.vdot(a, b) / denominator) if denominator else None


def spectrum(plane, bins=16):
    window = np.outer(np.hanning(plane.shape[0]), np.hanning(plane.shape[1]))
    power = abs(np.fft.fftshift(np.fft.fft2((plane-plane.mean()) * window))) ** 2
    power /= plane.size * np.mean(window**2)
    y, x = np.unravel_index(np.argmax(power), power.shape)
    fy, fx = [np.fft.fftshift(np.fft.fftfreq(n)) for n in plane.shape]
    grid = np.histogram2d(
        np.repeat(fy, len(fx)), np.tile(fx, len(fy)),
        bins=bins, range=[[-0.5, 0.5], [-0.5, 0.5]], weights=power.ravel()
    )[0]
    return dict(power_bins=grid.tolist(), peak_fy=float(fy[y]) if power[y, x] else None,
                peak_fx=float(fx[x]) if power[y, x] else None)


def mosaic_metrics(image, cfa, black, threshold, fft_size):
    result = {}
    for y, x in np.ndindex(2, 2):
        plane = image[y::2, x::2]
        unique = np.unique(plane)
        limit = threshold if cfa[y][x] == "G" else black[y][x] + 8
        row = dict(color=cfa[y][x], minimum=int(unique[0]), maximum=int(unique[-1]),
                   unique_codes=len(unique),
                   step_gcd=int(np.gcd.reduce(np.diff(unique))) if len(unique) > 1 else 0,
                   residues={str(m): np.bincount((plane % m).ravel(), minlength=m).tolist()
                             for m in (2, 4, 8, 16)},
                   same8=topology(image, (y, x), SAME, limit),
                   correlation={
                       "x1": correlation(plane[:, :-1], plane[:, 1:]),
                       "y1": correlation(plane[:-1, :], plane[1:, :]),
                       "diag1": correlation(plane[:-1, :-1], plane[1:, 1:]),
                   })
        if cfa[y][x] == "G":
            row["cross8"] = topology(image, (y, x), CROSS, limit)
        h, w = plane.shape
        sy, sx = min(h, fft_size), min(w, fft_size)
        py, px = (h-sy)//2, (w-sx)//2
        row["fft"] = spectrum(plane[py:py+sy, px:px+sx])
        result[f"{y}{x}"] = row
    return result


def photometry(image, dark, cfa, black, white, x, y, hot_dn):
    """Use frame-specific coordinates of the same registered star ID."""
    if not np.isfinite([x, y]).all():
        raise ValueError("star coordinates must be finite")
    left, top = round(x)-10, round(y)-10
    if left < 0 or top < 0 or left+21 > image.shape[1] or top+21 > image.shape[0]:
        raise ValueError("star aperture outside visible mosaic")
    yy, xx = np.mgrid[top:top+21, left:left+21]
    radius = np.hypot(xx-x, yy-y)
    aperture = radius <= 5
    core = radius <= 2
    sky = (radius >= 7) & (radius <= 9)
    sample = image[yy, xx].astype(float)
    hot_mask = dark[yy, xx] >= np.asarray(black)[yy % 2, xx % 2] + hot_dn
    if np.any(hot_mask & aperture):
        return {"status": "hot_pixel_overlap"}
    if np.any((sample >= white) & aperture):
        return {"status": "saturated"}
    colors = np.asarray(cfa)[yy % 2, xx % 2]
    flux, core_flux, peak = {}, {}, {}
    signal = np.zeros_like(sample)
    for py, px in np.ndindex(2, 2):
        phase = (yy % 2 == py) & (xx % 2 == px)
        background = sample[phase & sky & ~hot_mask & (sample < white)]
        if background.size < 4:
            return {"status": "insufficient_background"}
        signal[phase] = sample[phase] - np.median(background)
    for color in ("R", "G", "B"):
        mask = colors == color
        flux[color] = float(signal[mask & aperture].sum())
        core_flux[color] = float(signal[mask & core].sum())
        peak[color] = float(signal[mask & aperture].max())
    if min(flux.values()) <= 0:
        return {"status": "nonpositive_flux"}
    weights = np.maximum(signal, 0) * aperture
    centroid_x = float((weights * xx).sum() / weights.sum())
    centroid_y = float((weights * yy).sum() / weights.sum())
    variance = ((weights * ((xx-centroid_x)**2 + (yy-centroid_y)**2)).sum()
                / (2 * weights.sum()))
    return dict(status="ok", flux=flux, core_flux=core_flux, peak=peak,
                psf_centroid_dx=centroid_x-x, psf_centroid_dy=centroid_y-y,
                psf_fwhm_moment=float(2.355 * np.sqrt(variance)),
                color_ratios={f"{c}/G": flux[c]/flux["G"] for c in ("R", "B")})
