# Interface bonding: BISAR comparison

The reproducible benchmark is `python -m examples.compare_bisar`; its recorded
references were regenerated with the local pyBISAR 2.0.2 Shell BISAR Fortran
solver. The tests compare vertical displacement at depths 99, 249 and 499 mm,
under a 40 kN circular load of radius 150 mm. The layers (thickness mm,
modulus MPa, Poisson ratio) are (100, 5000, 0.35), (150, 1000, 0.35),
(250, 300, 0.40) and the half-space (80, 0.45).

The input parameters are not directly interchangeable. For this SI model,
pyBISAR passes reduced compliance `k` to its solver in its internal inch
units. Equating the interface shear-spring terms yields the equivalent
OpenPave bond factor for each upper layer:

    bond = 1 / (1 + 25.4 * k * (1 + poisson) / modulus_MPa)

In particular, BISAR k=1000 is a finite compliance, whereas OpenPave bond=0
is its zero-shear limit. With equivalent inputs, the maximum absolute relative
difference in these 24 vertical displacement comparisons is about 0.052%.
This is a limited benchmark, not a general accuracy guarantee.

## Extended benchmark

Run `python -m examples.bisar_extended` to compare OpenPave against the checked-in
`examples/bisar_extended_reference.json`. The references were generated using
pyBISAR 2.0.2 and can be regenerated with `python -m examples.bisar_extended
--generate` when that optional package is installed. This invokes the BISAR
Fortran solver; regular comparisons and tests do not require pyBISAR.

The model definitions in the script cover two, three and four layers, single
loads of 25 kN / 100 mm radius and 50 kN / 175 mm radius, and two 30 kN loads
of 125 mm radius spaced 360 mm apart. Each geometry has fully bonded, mixed
and high-compliance interface cases (nine cases, 45 points). The points include
both sides of the first interface, off-axis positions and the half-space. The
comparison checks vertical and horizontal displacement, vertical normal stress
and xz shear stress (180 component values). Only vertical surface loading is
covered; no horizontal load is applied.

The largest vertical-displacement relative difference is 0.1201% for the
bonded four-layer twin-load model at (0, 0, 700) mm: BISAR gives 0.36771876 mm
and OpenPave 0.36816008 mm. Across the extended cases the largest absolute
differences are 0.000442 mm in vertical displacement, 0.000045 mm in horizontal
displacement, 0.0000081 MPa in vertical stress, and 0.0000033 MPa in xz shear.
The cause of the twin-load discrepancy has not been established. These cases
broaden coverage but do not establish accuracy for all structures or loads.

As an exploratory calculation, the underlying BISAR Fortran solver was also
run with k above pyBISAR's documented maximum of 1000, with vertical loading
only. For all three interfaces k=1e7, the vertical displacements were
[0.56815890, 0.54078084, 0.47477803] mm; OpenPave bond=0 gave approximately
[0.56821219, 0.54080435, 0.47477645] mm. These out-of-range BISAR inputs are
not part of the supported pyBISAR API and should not be treated as a certified
reference; they provide a numerical limit check only.

The slip solver now anchors each layer's exponentially growing and decaying
modes at its bottom and top respectively. This keeps the matrix coefficients
bounded at short wavelengths, without switching to the bonded solution merely
because the integration frequency is large. With bond=0 at all interfaces,
the computed shear stresses at x=100 mm on both sides of the three interfaces
are below 2e-16 MPa (previously 0.00223 MPa at the top interface). Tests also
check x positions just above and below the interface, and single slipping
interfaces with the others bonded.

For a supported BISAR comparison, with k=1000 at all interfaces and equivalent
OpenPave bond values, the six points on both sides of those interfaces at
x=100 mm agree within 2.1e-5 MPa in sigma_xx, 5e-7 MPa in sigma_zz,
2.4e-8 MPa in tau_xz, and 6.5e-6 mm in displacement. These absolute errors
are for this particular geometry and do not establish general accuracy.

At k=1e7, outside pyBISAR's documented input range, BISAR gave interface
shear stresses between about -8.34e-7 and -2.31e-8 MPa and vertical
interface displacements [0.5427429, 0.5205910, 0.4622095] mm. The OpenPave
full-slip values were approximately [0.5427387, 0.5205882, 0.4622069] mm.
This extrapolation is a numerical limit check, not a supported BISAR reference.
The solver still falls back to the older recursive method if the assembled
system is singular; the tests do not establish behavior for every structure.
