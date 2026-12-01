# Stage 8.1 — Forward-looking sonar simulation: literature review

Written on 2026-11-30, before the observation model was chosen. A read-only
search agent read the primary sources (papers, simulator code and device data
sheets); this file condenses its report.

**How far each claim was checked** (tags after a citation):
- untagged: read in the source itself
- `[abs]`: abstract only
- `[meta]`: bibliographic data only
- `[sec]`: known only from another paper's description
- `[draft]`: read from a conference draft
- `[code]`: read from source code or documentation
- `[drv]`: the review's own derivation or calculation

**Not accessible:** Cieślak 2019 (connection refused), the Cerqueira 2017 full
text, and the Francois–Garrison PDFs.

## 1. What a forward-looking sonar image is

- **Image formation.** The sonar transmits one fan-shaped pulse and forms many
  narrow receive beams. Each beam is a column of the image and each range bin
  a row; each pixel is the echo intensity of one range × bearing cell [17, 18].
- **Elevation ambiguity.** A 3D point at range r, bearing θ and elevation φ is
  imaged at (r, θ) only. Every echo on the arc of constant range across the
  vertical beam lands in the same pixel [1, 4]. The display is close to an
  orthographic projection [1].
- **What the image shows.** A strong return usually means an object standing
  above the seafloor, normally followed by a dark acoustic shadow, which is a
  region with no return [1, 4]. Brightness also depends on material, source
  level, receiver sensitivity, range and grazing angle [1].

**Commercial devices**

| Device | Frequency | Beams | Horizontal fan | Beam width | Range resolution | Vertical | Max range |
|---|---|---|---|---|---|---|---|
| Oculus M750d [5] | 750 kHz / 1.2 MHz | 512 | 130° | 1° / 0.6° | 4 / 2.5 mm | 20° | 120 / 40 m |
| BlueView M900 Mk2 [6] | 900 kHz | 768 | 130° | 1° | 13 mm | 12° | 100 m |
| Gemini 720is [7, 8] | 720 kHz | 512 | 120° | 1.0° | 4–8 mm (sources differ) | 20° | 120 m |
| ARIS Explorer 3000 [9] | 3.0 / 1.8 MHz | 128 | 30° | 0.25° | 3 mm | 15° | 5 / 15 m |

## 2. Echo intensity

- **Sonar equation** [10]: EL = SL − 2TL + TS.
  - Transmission loss: TL = 20 log10 R + αR (spherical spreading plus
    absorption).
  - Point targets therefore weaken as R⁻⁴·10^(−αR/5).
- **Seafloor echoes** [10]: target strength is TS = S_b + 10 log A, where the
  insonified area grows with range. Echoes therefore fall about as R⁻³ at
  oblique incidence.
- **Absorption** [11–13] [drv], seawater at 35 psu and 10–20 °C, by
  Francois–Garrison:

  | Frequency | Absorption |
  |---|---|
  | 0.7 MHz | 0.20 dB/m |
  | 0.9 MHz | 0.27–0.30 dB/m |
  | 1.2 MHz | 0.41–0.50 dB/m |

  The Ainslie–McColm formula [14, as used in 20] gives values 6–8% higher.
- **Backscatter against incidence angle** [10]:
  - Lambert's law, cos²θ (20 log cos θ), and Lommel–Seeliger, cos θ; data are
    fitted with cosⁿθ.
  - These laws miss the specular peak near normal incidence, which needs facet
    models.
  - Seafloor types differ by 20–30 dB at the same angle.
  - The review found no verified seafloor backscatter data at 0.7–1.2 MHz.
- **Summing, not averaging, ray hits.**
  - Choi et al. [15] weight each ray by Lambert's law per unit area times the
    ray footprint, which nets to μ cos α per ray. This keeps the
    insonified-area term.
  - Several simulators instead average the hits in each bin, which loses that
    term [18, 20, 23] [drv].
- **Time-varying gain (TVG)** compensates transmission loss and is often
  partly proprietary [10].
  - The natural laws are 30 log R + 2αR for seafloor and 40 log R + 2αR for
    point targets [drv from 10].
  - A 40 log R gain over-brightens the far seafloor.

## 3. Shadows and occlusion

- **Computing first surfaces.** Simulators use depth buffers or rasterization
  (Stonefish [22, 23] [code]; Choi [15]; Cerqueira [20]), ray casting (DeMarco
  [25]; Kwak [4]), tube tracing (Guériot et al. [26, 27] [meta/sec]) or an
  octree (HoloOcean [17]).
- **Back faces.** HoloOcean keeps only the first cluster along each ray and
  culls faces facing away (n·v ≤ 0) [17].
- **Shadow length** [drv]. For an object of height h on a flat seafloor, seen
  from altitude H > h, the ground shadow is L = d·h/(H − h), with d the ground
  range of the top's far edge. **When H ≤ h the shadow reaches the maximum
  range.** Stage 8.1 works in exactly this regime: every object is taller than
  the sonar's altitude. Zhou et al. [35] estimate height from shadow length.

## 4. Resolution

- **Beam pattern.** A uniform line array has intensity pattern sinc², with
  aperture L/λ ≈ 0.884/θ₃dB [15]. Shading lowers the sidelobes and widens the
  main lobe [31]:

  | Shading | Peak sidelobe | −3 dB width (relative) |
  |---|---|---|
  | uniform | −13 dB | 0.89 |
  | Hann | −32 dB | 1.44 |
  | Hamming | −43 dB | 1.30 |

  The review found no published sidelobe levels for the devices above.
- **Range resolution** is cτ/2 [10].
- **Point-spread functions in simulators.** Choi et al. apply explicit azimuth
  and range point-spread functions, with beams sampled finer than the −3 dB
  width [15]. Several others only bin hits [20, 23].

## 5. Noise and false returns

- **Speckle.** Many random scatterers per resolution cell give a Rayleigh
  amplitude, which is an exponential intensity [10]. Sparse or patchy
  scatterers give heavier tails (K, Weibull, log-normal) [32] [abs].
- **Speckle in simulators:**
  - Choi sums complex-Gaussian scatterer amplitudes coherently [15].
  - HoloOcean multiplies by Gaussian noise and adds Rayleigh noise growing with
    range [18].
  - Cerqueira multiplies and adds Gaussian noise [20].
- **False returns:**
  - sidelobe leakage [15]
  - multipath [18, 20]
  - azimuth streaks [18]
  - crosstalk near objects [33] [abs]
  - ghosts near the surface or seabed [34] [abs]

## 6. What existing simulators model

| Simulator | Model |
|---|---|
| HoloOcean [17, 18] | Octree; first-cluster shadows; back-face culling; cos × impedance intensity; multipath; range diffusion; multiplicative Gaussian plus additive Rayleigh noise |
| Stonefish [21–24] | GPU per-pixel range and cos × restitution; averaged per-beam histograms; Gaussian noise ([21] not accessed; read from code) |
| Choi et al. 2021, DAVE [15, 16] | Depth-buffer rays; Lambert; coherent complex-Gaussian scattering; spreading and absorption; sinc sidelobes |
| DeMarco et al. 2015 [25] | Ray point cloud; cos(incidence) × reflectivity; ad hoc noise |
| Cerqueira et al. 2017, 2020 [19, 20] | Rasterization plus selected ray-traced reverberation; attenuation; speckle; the only one compared quantitatively with a real device (Gemini 720i) |
| Kwak et al. 2015 [4] | 128 × 281 rays (ARIS); viscous absorption; impedance reflection; no noise |
| Bell & Linnett 1997 [28]; Coiras & Groen 2009 [29] | Side-scan sonar simulation (refraction, seabed scattering, Lambertian point scatterers) |

## 7. What a calibrated simulator would need

A calibrated simulator needs all of the following [10, 36]. Stage 8.1 has none
of them, so it is **a physically motivated approximation, not a calibrated
acoustic simulator**:
- the device's measured transmit and receive beam patterns
- source level against power setting, and receiver sensitivity
- pulse length and bandwidth
- absolute gain and TVG, including saturation, plus ADC range and self-noise
- measured target strength of the objects
- measured seafloor backscatter against angle at the operating frequency
- the measured sound-speed profile and absorption
- quantitative validation against recorded images

Only Cerqueira et al. [20] report image metrics against a real sonar.

## 8. What Stage 8.1 takes from this, and what it leaves out

**Taken from the literature**
- First-surface visibility from exact ray–pixel intersections, with nothing
  beyond the first hit; compare HoloOcean's first cluster and back-face
  culling [17].
- Lambert backscatter plus a narrow specular lobe [10].
- Area-weighted sums of hits, not averages [15].
- Spreading and absorption: 0.3 dB/m at 0.9 MHz [11–13].
- Gain of 30 log R + 2αR, the seafloor law [10].
- A Hann-shaded beam pattern: 1° at −3 dB, −32 dB sidelobes [31].
- A Gaussian pulse envelope [15].
- Coherent complex-Gaussian speckle, fixed for static scatterers, plus additive
  complex receiver noise [15].
- Sidelobe ghosts and random clutter as false returns [15, 18].

**Default device parameters**, in the range of [5–8]: 0.9 MHz, a 120° fan, 256
beams and a 1° beam width.

**Coarsened on purpose.** Range bins are 5 cm, far coarser than real devices,
because the world itself is pixelated at 10 cm.

**Left out**, all listed as limitations:
- elevation (no vertical beam pattern, no layover, no near-range dimming)
- slant-range correction
- multipath and crosstalk
- Doppler
- refraction
- finite shadows from object height (the user chose tall opaque objects)

**Pitfalls the design avoids**, all noted by the review:
- rendering occupancy as grayscale
- returns from back faces or interiors
- surface normals taken from a smoothed mask, which reaches behind the visible
  surface
- averaging hits per bin
- per-frame normalization
- fresh speckle on static scenes, which flickers
- aliasing from rays coarser than a pixel

## References

1. Johannsson H., Kaess M., Englot B., Hover F., Leonard J. (2010). Imaging sonar-aided navigation for autonomous underwater harbor surveillance. IROS, 4396–4403. doi:10.1109/IROS.2010.5650831
2. Westman E., Gkioulekas I., Kaess M. (2020). A volumetric albedo framework for 3D imaging sonar reconstruction. ICRA, 9645–9651. doi:10.1109/ICRA40945.2020.9197042
3. Aykin M.D., Negahdaripour S. (2016). Modeling 2-D lens-based forward-scan sonar imagery for targets with diffuse reflectance. IEEE J. Oceanic Eng. 41(3):569–582. doi:10.1109/JOE.2015.2503818 [abs]
4. Kwak S., Ji Y., Yamashita A., Asama H. (2015). Development of acoustic camera-imaging simulator based on novel model. IEEE EEEIC, 1719–1724. doi:10.1109/EEEIC.2015.7165431
5. Blueprint Subsea. Oculus M-series specifications. https://www.blueprintsubsea.com/oculus/oculus-m-series (accessed 2026-11-30)
6. Teledyne BlueView (2021). M900 Mk2 datasheet PLD20590-3.
7. Tritech. Gemini 720is product page. https://tritech.co.uk/products/gemini-720is (accessed 2026-11-30)
8. VideoRay (2017). Gemini 720is accessory data sheet.
9. Sound Metrics. ARIS Explorer 3000 flyer.
10. Lurton X., Lamarche G. (eds.) (2015). Backscatter measurements by seafloor-mapping sonars: guidelines and recommendations. GeoHab Backscatter Working Group.
11. Francois R.E., Garrison G.R. (1982). Sound absorption based on ocean measurements, Part I. J. Acoust. Soc. Am. 72(3):896–907. doi:10.1121/1.388170 [meta]
12. Francois R.E., Garrison G.R. (1982). Part II: boric acid contribution and equation for total absorption. J. Acoust. Soc. Am. 72(6):1879–1890. doi:10.1121/1.388673 [meta]
13. Caress D.W., Chayes D.N. (2013). mbabsorption manual page, MB-System 5.0 (Francois–Garrison coefficients).
14. Ainslie M.A., McColm J.G. (1998). A simplified formula for viscous and chemical absorption in sea water. J. Acoust. Soc. Am. 103(3):1671–1672. doi:10.1121/1.421258
15. Choi W.-S. et al. (2021). Physics-based modelling and simulation of multibeam echosounder perception for autonomous underwater manipulation. Frontiers in Robotics and AI 8:706646. doi:10.3389/frobt.2021.706646
16. Zhang M.M. et al. (2022). DAVE Aquatic Virtual Environment: toward a general underwater robotics simulator. IEEE/OES AUV Symposium. doi:10.1109/AUV53081.2022.9965808 [meta]
17. Potokar E., Ashford S., Kaess M., Mangelson J. (2022). HoloOcean: an underwater robotics simulator. ICRA, 3040–3046. doi:10.1109/ICRA46639.2022.9812353
18. Potokar E. et al. (2022). HoloOcean: realistic sonar simulation. IROS, 8450–8456. doi:10.1109/IROS47612.2022.9981119
19. Cerqueira R. et al. (2017). A novel GPU-based sonar simulator for real-time applications. Computers & Graphics 68:66–76. doi:10.1016/j.cag.2017.08.008 [sec]
20. Cerqueira R., Trocoli T., Albiez J., Oliveira L. (2020). A rasterized ray-tracer pipeline for real-time, multi-device sonar simulation. Graphical Models 111:101086. doi:10.1016/j.gmod.2020.101086 (read as arXiv:2001.03539)
21. Cieślak P. (2019). Stonefish: an advanced open-source simulation tool designed for marine robotics, with a ROS interface. OCEANS 2019 Marseille. doi:10.1109/OCEANSE.2019.8867434 [not accessed]
22. Stonefish documentation, Sensors. https://stonefish.readthedocs.io/en/latest/sensors.html [code]
23. Stonefish source code, shaders sonarInput.frag and flsOutput.comp. https://github.com/patrykcieslak/stonefish [code]
24. Grimaldi M. et al. (2025). Stonefish: supporting machine learning research in marine robotics. arXiv:2502.11887
25. DeMarco K.J., West M.E., Howard A.M. (2015). A computationally-efficient 2D imaging sonar model for underwater robotics simulations in Gazebo. OCEANS 2015 MTS/IEEE Washington. doi:10.23919/OCEANS.2015.7404349 [draft]
26. Guériot D., Sintes C. (2010). Forward looking sonar data simulation through tube tracing. OCEANS'10 IEEE Sydney. doi:10.1109/OCEANSSYD.2010.5603867 [meta]
27. Guériot D., Sintes C., Garello R. (2007). Sonar data simulation based on tube tracing. OCEANS 2007 Europe. doi:10.1109/OCEANSE.2007.4302474 [sec]
28. Bell J.M., Linnett L.M. (1997). Simulation and analysis of synthetic sidescan sonar images. IEE Proc. Radar, Sonar and Navigation 144(4):219–226. doi:10.1049/ip-rsn:19971311 [abs]
29. Coiras E., Groen J. (2009). Simulation and 3D reconstruction of side-looking sonar images. In: Advances in Sonar Technology, InTech, ch. 1. doi:10.5772/39406
30. Brown D.C., Johnson S.F., Olson D.R. (2017). A point-based scattering model for the incoherent component of the scattered field. J. Acoust. Soc. Am. 141:EL210–EL215. doi:10.1121/1.4976584 [meta]
31. Harris F.J. (1978). On the use of windows for harmonic analysis with the discrete Fourier transform. Proc. IEEE 66(1):51–83. doi:10.1109/PROC.1978.10837
32. Abraham D.A., Lyons A.P. (2002). Novel physical interpretations of K-distributed reverberation. IEEE J. Oceanic Eng. 27(4):800–813. doi:10.1109/JOE.2002.804324 [abs]
33. Sung M., Cho H., Kim T., Joe H., Yu S.-C. (2019). Crosstalk removal in forward scan sonar image using deep learning for object detection. IEEE Sensors J. 19(21):9929–9944. doi:10.1109/JSEN.2019.2925830 [abs]
34. Liu Y., Negahdaripour S. (2024). Ghost removal from forward-scan sonar views near the sea surface. Remote Sensing 16(20):3814. doi:10.3390/rs16203814 [abs]
35. Zhou X., Wang Y., Mizuno K. (2024). Target height estimation using a single acoustic camera for compensation in 2D seabed mosaicking. arXiv:2411.12338
36. Foote K.G. et al. (2005). Protocols for calibrating multibeam sonar. J. Acoust. Soc. Am. 117(4):2013–2027. doi:10.1121/1.1869073 [meta]
