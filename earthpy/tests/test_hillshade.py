"""Tests for the hillshade function."""

import numpy as np
import pytest
import earthpy.spatial as es


@pytest.fixture
def hillshade_arr():
    """Create 2-dimensional array of shape (6,6) for testing
    input array to hillshade function."""
    arr = np.array([[0, 0, 0, 0, 0, 0], [0, 0, 0, 0, 0, 1]])
    return arr


@pytest.fixture
def hillshade_result():
    """Create 2-dimensional array of shape (6,6) of expected
    returned array using hillshade_arr() as input."""
    result = np.array(
        [
            [
                217.6561146,
                217.6561146,
                217.6561146,
                217.6561146,
                217.6561146,
                236.3280573,
            ],
            [
                217.6561146,
                217.6561146,
                217.6561146,
                217.6561146,
                236.64794705,
                253.16381636,
            ],
        ]
    )
    return result


def test_hillshade_result(hillshade_arr, hillshade_result):
    """Returned array using hillshade_arr as input should equal
    hillshade_result."""

    # Tolerance used for floating point numbers
    assert np.allclose(
        es.hillshade(hillshade_arr, azimuth=315, altitude=45),
        hillshade_result,
        atol=1e-10,
        rtol=1e-10,
    )


def test_hillshade_shape(hillshade_arr):
    """A 3-dimensional array should return a ValueError."""

    # Test 3-dimensional array
    hillshade_arr_3d = hillshade_arr[np.newaxis, :]

    # Check ValueError
    with pytest.raises(
        ValueError, match="Input array should be two-dimensional"
    ):
        es.hillshade(hillshade_arr_3d, azimuth=315, altitude=45)


def test_hillshade_altitude(hillshade_arr):
    """An altitude value >90 returns a ValueError."""

    # Check ValueError
    with pytest.raises(
        ValueError,
        match="Altitude value should be less than or equal to 90 degrees",
    ):
        es.hillshade(hillshade_arr, azimuth=315, altitude=100)


def test_hillshade_azimuth(hillshade_arr):
    """An azimuth value >360 returns a ValueError."""

    # Check ValueError
    with pytest.raises(
        ValueError,
        match="Azimuth value should be less than or equal to 360 degrees",
    ):
        es.hillshade(hillshade_arr, azimuth=375, altitude=45)


def test_hillshade_default_resolution(hillshade_arr, hillshade_result):
    """Default resolution equals explicit resolution=1 and resolution=(1, 1)."""
    for res in (1, 1.0, (1, 1), [1.0, 1.0]):
        assert np.allclose(
            es.hillshade(
                hillshade_arr, azimuth=315, altitude=45, resolution=res
            ),
            hillshade_result,
            atol=1e-10,
            rtol=1e-10,
        )


@pytest.mark.parametrize("scale", [0.5, 10.0, 25.0, 30.0])
def test_hillshade_resolution_scaling_invariance(hillshade_arr, scale):
    """Scaling elevation and pixel resolution by the same factor is invariant."""
    expected = es.hillshade(
        hillshade_arr, azimuth=315, altitude=45, resolution=1
    )
    actual = es.hillshade(
        hillshade_arr * scale, azimuth=315, altitude=45, resolution=scale
    )
    assert np.allclose(actual, expected, atol=1e-12, rtol=1e-12)


def test_hillshade_coarse_dtm_analytical_slope():
    """Coarse-resolution DTM matches analytical illumination with resolution."""
    # North-facing 10-degree planar slope sampled on a 25 m grid
    res = 25.0
    slope_rad = np.deg2rad(10.0)
    rows, cols = np.mgrid[0:6, 0:6]
    dem = rows * res * np.tan(slope_rad)

    # Sun directly north (azimuth=0) at altitude=45 degrees
    alt_rad = np.deg2rad(45.0)
    expected_shaded = np.sin(alt_rad) * np.cos(slope_rad) + np.cos(
        alt_rad
    ) * np.sin(slope_rad)
    expected = 255.0 * (expected_shaded + 1.0) / 2.0

    shade_correct = es.hillshade(dem, azimuth=0, altitude=45, resolution=res)
    shade_default = es.hillshade(dem, azimuth=0, altitude=45)

    assert np.allclose(shade_correct, expected, atol=1e-12, rtol=1e-12)
    # Without resolution, the gradient is 25x oversteepened
    assert not np.allclose(shade_default, expected, atol=1.0)


@pytest.mark.parametrize("azimuth", [0, 90, 180, 270, 315])
@pytest.mark.parametrize(
    "res_factory",
    [
        lambda dy, dx: (dy, dx),
        lambda dy, dx: [dy, dx],
        lambda dy, dx: np.array([dy, dx]),
    ],
)
def test_hillshade_anisotropic_resolution(azimuth, res_factory):
    """Rectangular pixel resolution (row_res, col_res) preserves true slope."""
    row_res, col_res = 20.0, 10.0
    grad_row, grad_col = 0.25, -0.4
    rows, cols = np.mgrid[0:6, 0:6]

    dem_unit = grad_row * rows + grad_col * cols
    dem_rect = grad_row * (rows * row_res) + grad_col * (cols * col_res)

    expected = es.hillshade(dem_unit, azimuth=azimuth, altitude=45)
    actual = es.hillshade(
        dem_rect,
        azimuth=azimuth,
        altitude=45,
        resolution=res_factory(row_res, col_res),
    )
    assert np.allclose(actual, expected, atol=1e-12, rtol=1e-12)


@pytest.mark.parametrize(
    "resolution",
    [
        np.int64(25),
        np.float64(25.0),
        np.array(25.0),
        (np.float64(25.0), np.int64(25)),
        (np.array(25.0), np.array(25.0)),
    ],
)
def test_hillshade_numpy_scalar_resolution(hillshade_arr, resolution):
    """NumPy scalar and 0-D array resolutions match Python float resolution."""
    expected = es.hillshade(
        hillshade_arr, azimuth=315, altitude=45, resolution=25.0
    )
    actual = es.hillshade(
        hillshade_arr, azimuth=315, altitude=45, resolution=resolution
    )
    assert np.allclose(actual, expected, atol=1e-12, rtol=1e-12)


@pytest.mark.parametrize(
    "bad_arr",
    [
        np.array(1.0),
        np.array([0, 1]),
        np.array([0, 1, 2, 3]),
    ],
)
def test_hillshade_non_2d_arrays(bad_arr):
    """0-D and 1-D arrays (including length 2) raise ValueError."""
    with pytest.raises(
        ValueError, match="Input array should be two-dimensional"
    ):
        es.hillshade(bad_arr, azimuth=315, altitude=45)


@pytest.mark.parametrize(
    "bad_resolution",
    [
        0,
        0.0,
        -1,
        -25.0,
        np.nan,
        np.inf,
        -np.inf,
        True,
        False,
        np.bool_(True),
        None,
        "25",
        b"25",
        1 + 2j,
        (),
        (10,),
        (10, 20, 30),
        (10, 0),
        (0, 10),
        (-5, 10),
        (10, -5),
        (10, np.nan),
        (np.inf, 10),
        (True, 10),
        (10, False),
        ("10", 20),
        (10, 1 + 0j),
        {10, 20},
        {10: "row", 20: "col"},
        np.ma.masked,
        np.ma.masked_array(10.0, mask=True),
        np.ma.array([10.0, 20.0], mask=[False, True]),
        (10.0, np.ma.masked),
        (10.0, np.ma.masked_array(20.0, mask=True)),
        np.array([[10, 20], [30, 40]]),
    ],
)
def test_hillshade_invalid_resolution(hillshade_arr, bad_resolution):
    """Non-positive, non-finite, or malformed resolution raises ValueError."""
    with pytest.raises(ValueError, match="Resolution"):
        es.hillshade(
            hillshade_arr, azimuth=315, altitude=45, resolution=bad_resolution
        )


def test_hillshade_masked_array_with_resolution(hillshade_arr):
    """Masked elevation arrays preserve masks and honor explicit resolution."""
    mask = np.zeros_like(hillshade_arr, dtype=bool)
    mask[0, 0] = True
    masked_dem = np.ma.array(hillshade_arr * 25.0, mask=mask)
    expected = es.hillshade(hillshade_arr, azimuth=315, altitude=45)
    actual = es.hillshade(masked_dem, azimuth=315, altitude=45, resolution=25)
    assert isinstance(actual, np.ma.MaskedArray)
    assert actual.mask[0, 0]
    unmasked = ~actual.mask
    assert unmasked.any()
    assert np.allclose(
        actual.data[unmasked], expected[unmasked], atol=1e-12, rtol=1e-12
    )
