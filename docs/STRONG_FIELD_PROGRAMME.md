# Strong-field implementation programme

**Evolving Spacetime Expansion Theory (ESET) · 1 January 2027 · SF-1 through SF-8**

**Can the specified elastic and memory stresses change a collapsing solution before it reaches a singular attractor, while preserving causal evolution and a controlled exterior?** Four outcomes must be distinguishable. Collapse can persist, the solution can leave the model's domain, the calculation can lose resolution, or a competing regular evolution can emerge. A code failure gives no evidence for a bounce.

The parent packet `STRONG-FIELD` remains `SCIENCE_BLOCKED`. This is a research plan. [Current benchmarks](STRONG_FIELD.md) are executable. The [build map](BUILD_PLAN.md#strong-field) and [registry](../registry/build_plan.json) list the acceptance dependencies. Inspect any packet with `python tools/project_plan.py --packet SF-5`. These local planning labels make no assignments to the sealed graph.

## Scope of the first implementation

PR #85 supplied two stress histories with different triggers **and** different equations, a homogeneous contracting fluid with optional shear, and optical controls. PR #86 isolates the two changes on identical prescribed histories. It covers part of SF-1 and SF-2 and the prescribed-data input to SF-5. It does not evolve a collapsing wave spacetime. The first open calculation is passage through zero effective viscosity, followed by pressure gradients in a fixed formulation.

| Stage | What can run now | Deliverable still needed to accept the stage |
|---|---|---|
| SF-1 | Signed, dual, frame and Kerr probes, analytic zero detection | Reviewed domain, invariant reconstruction and threshold event tests |
| SF-2 | Three-arm comparison, two solvers in the homogeneous case | Zero-set analysis and a sourced constitutive scaling domain |
| SF-3 | Raychaudhuri budgets and trace-free beam | Independent Jacobi evolution and elastic shear budget |
| SF-4 | Local speed and residual checks only | Activated initial and boundary value problem with a reviewed proof |
| SF-5 | Prescribed echoes and homogeneous controls | Converged matched spatial evolutions |
| SF-6 | Fixed-drive scalar sensitivities | Constrained gravitational return operator and nonlinear checks |
| SF-7 | GR reference labels, endpoint formula, local Kerr and synthetic news | Radiation and visibility measured from each computed metric |
| SF-8 | A common-history control | Independent regularity, completeness and continuation arguments |

SF-3 and SF-4 can proceed in parallel once SF-1 and SF-2 define a domain. Only the fixed-background part of SF-3 is a prerequisite for SF-5. The coupled shear budget is tested in SF-5. SF-6 and SF-7 then use the same frozen evolution families. SF-8 depends on both.

## Source and experiment contract

Use the [source register](SOURCE_CROSSWALK.md#sf-vacuum) for the six pinned preprints at `HMarcusWH/math@a2bbc6f`, the historical Addendum E and v1.3.4, and the separate fixed-$M_P$ v1.7.2 theory. The papers supply mathematical benchmarks under their own hypotheses. Direct replication requires a data construction and a check of those hypotheses. The current controls use the stated results without independently certifying the proofs.

| Paper | Target in this programme | Decisive distinction |
|---|---|---|
| I, Theorems A/B | SF-8 | Common past versus uniqueness of maximal extensions |
| II, Theorem 2.5 | SF-7, SF-8 | Finite observation window versus terminal Bondi cut |
| III, Theorems A/B | SF-3, SF-5 | Vacuum shear focusing versus matter Ricci focusing |
| IV, Theorem A | SF-6 | One scalar multiplier versus stability in a reduced state space |
| V, Theorem A | SF-1, SF-2, SF-5, SF-6 | Sign-changing growth versus a prescribed positive envelope |
| VI, Theorems A and 30.1 | SF-1, SF-7 | Curvature at a crossing versus the largest visible curvature |

For every future run freeze the following before looking at outcomes.

- Give each system a finite identity. Bind the equations and parameter functions, data generator, coordinate choices, frame, units, initialization, boundary treatment, resolution ladder, stopping events and error budget to input hashes. Record the implementation, environment, commands, outputs and negative controls. Changed assumptions require a new identity.
- Use signature $(-,+,+,+)$ and a declared material frame wherever it exists. In the dimensionless controls $8\pi G=c=1$. Supply a conversion to physical scales for any proposed physical family. In pure vacuum an optical frame is a diagnostic choice. A material velocity, thermodynamic state or nonzero viscosity requires a source. Do not silently add matter to the vacuum solution.
- Compare a labelled `EXTERNAL_REFERENCE_CONTROL_ONLY` vacuum or GR evolution, a consistent material solution with memory off, and the active material solution. Specify which charges, waves, intrinsic geometry and asymptotic conditions are matched. Re-solve constraints after a stress change. If exact matching fails, quantify mismatch before interpreting the difference.
- For spatial numerics use at least three refinements, an independent diagnostic and perturbations of gauge and outer boundary. Freeze tolerances and the comparison norm per family. Estimate truncation, domain, interpolation and extraction errors separately. An effect indistinguishable from these uncertainties is `INCONCLUSIVE`. Preserve failed controls. Never equate numerical convergence with a theorem.

## SF-1 — Curvature triggers and zero sets

Does the trigger stay defined and identify the intended tidal regime?

1. Reconstruct $I_R$, $I_P$, $E^2$ and $B^2$ from independent tensor contractions with explicit dual orientation. Compare the signed historical trigger with even exponent, the native trigger on $\sqrt{I_R^2+I_P^2}$ and the observer-dependent $8W_n$. Preserve the native domain $n\ge2$.
2. Use flat, Schwarzschild, opposite-spin Kerr, conformally flat Ricci, pure-wave and equal-electric/magnetic controls. Test sign, normalization, spin reversal, dimensional rescaling, underflow, the origin and directional derivatives. Include large tidal components with both scalar invariants zero.
3. Locate zero and threshold events independently of the evolution grid. Record left and right limits, invariant values, frame validity and derivative residuals. Trace any difference between an event and the largest visible curvature to SF-7.

### Acceptance and stopping rules

Deliver an invariant and event table with analytic or independently contracted references. Reject negative activation, poles, complex values, missed events and false zeros from underflow. A type-N blind spot limits any claim of universal tidal detection. Replacing the trigger would require a separately identified model and renewed SF-4 analysis.

## SF-2 — Transport, entropy and constitutive scaling

Is the response large and early enough to affect the source, and can it be continued through zero viscosity?

1. Preserve the [matched experiment](STRONG_FIELD.md#matched-echo-comparison) and its four baseline grids. Compare the constant and growing moduli, the relative time $\tau/\rho$, and the scale $8\pi G|\Pi|/\sqrt{|I_R|}$ only on nonzero phases. Separate bounded historical stress, the native target and actual full-law stress. A synthetic growth exponent gives no law for $\chi$.
2. On $b,T,\tau,Z>0$, compare direct pressure and $Y=\Pi\sqrt{\tau/(bZT)}$, with $Z=A\zeta$. Check material work, entropy production, off-state recovery and both transfer derivatives. A growing pressure perturbation need not imply growth in entropy coordinates.
3. For the next implementation, prescribe isolated zeros with known one-sided order, a zero interval and nearby nonzero minima. Determine one-sided traces of $Y$, $\Pi$, $\dot\Pi$, the entropy correction and the fluxes. Test for a cusp when $\sqrt A$ behaves like $|t-t_0|$. Do not extend the active change of variables to $Z=0$ by division. Explicitly separate weak, classical and excluded crossings.
4. Derive or constrain $\zeta/\tau$, material temperature and any $\chi$ dependence from the chosen source. Record where a bound on $M/(bT)$ holds and how gradients scale. Freeze the admissible range before any collapse campaign.

### Acceptance and stopping rules

Produce a tested matching law with its regularity and uniqueness conditions, or an explicit restricted domain with a stop at its boundary. A floor, automatic reset, negative production outside the error budget or an unexplained work imbalance fails the corresponding implementation. A restricted result cannot cover a trajectory that crosses an excluded set.

## SF-3 — Shear and optical focusing

Does material acceleration coincide with less focusing of light?

1. Fix the wave metric, affine normalization, screen basis and initial Jacobi map. Evolve the optical deformation matrix and, independently, the two Jacobi fields. Compare expansion against $d\log|\det J|/d\lambda$ and track the first conjugate point. Stop the expansion formulation before dividing by zero.
2. Recover flat propagation and the existing inverse-square, trace-free vacuum beam. Increase wave frequency and refine the time step independently. Compare integrated shear and area distortion before testing any effective matter limit from Paper III.
3. Record $\theta$, both shears, vorticity, total $R_{nn}$, total $R_{kk}$, $\nabla\cdot a$, lapse gradient and the separate pressure and anisotropic stress contractions. Include $\Pi(n\cdot k)^2$ exactly once in the Ricci budget. Compare the same rays or matched initial directions with shear response switched off and on where admissible.

### Acceptance and stopping rules

Deliver synchronized ray histories, a focusing balance and caustic brackets. Reject double counting or unresolved screen dependence. If matter slows while light still focuses, record both signs. The claim that positive bulk pressure alone forces null defocusing already fails the algebraic sign test.

## SF-4 — Activated equations and well-posedness

Which evolution system actually represents the proposed curvature response?

1. Write the full field list, gauge, order, constitutive derivatives, constraint subsystem and boundary data. Trace second metric derivatives in the trigger and derivatives of pressure in the momentum equation. Examine an auxiliary-curvature realization with compatibility constraints and a separately identified order-reduced approximation. For the latter state the expansion parameter and residual order. Require a reviewed selection before interpreting an active simulation.
2. Derive the principal symbol in arbitrary spatial directions, including anisotropic prestress, active, saturated and near-zero states. Prove an appropriate energy estimate or uniformly controlled diagonalization, real characteristics and the declared causal bounds. Sampled eigenvalue checks are regression tests. Include coincident speeds and the zero matching surface from SF-2.
3. Derive constraint propagation and admissible incoming boundary fields. Verify exact off recovery. Exercise manufactured solutions, injected constraint errors, gauge perturbations, boundary reflection and shrinking time steps. Distinguish a finite worldtube from asymptotic or characteristic initial data.

### Acceptance and stopping rules

Store the derivation, admissible state inequalities, independent review, counterexamples and solver contract. A loss of hyperbolicity, uncontrolled constraint mode, singular denominator or acausal characteristic invalidates that domain. Missing estimates block the corresponding coupling claim. Keep the existing periodic FTH4 statement scoped to its original hypotheses.

## SF-5 — Coupled collapse and backreaction

Does activation change the geometry before resolution or the constitutive domain is lost?

1. Calibrate time integration on the prescribed echo and the flat FLRW/Bianchi I pair. Preserve the observed shorter time to the same scale factor under activation. This positive-energy contracting ansatz cannot bounce.
2. Build an inhomogeneous matter test with a variable lapse, regular center, resolved pressure gradients and a constraint-consistent outer boundary. Monitor areal radius, compactness, both null expansions, worldline acceleration and shell crossing. In a spherical interior use the proper-time velocity $N^{-1}\partial_t R$. Spherical symmetry excludes radiative vacuum degrees of freedom.
3. Only after SF-4, advance to nonspherical wave data with a specified material domain and a separately constructed GR reference. Vary pulse amplitude, width, polarization and phase in predefined families. Recover the shear budgets of SF-3. Use proper or affine time to define the shrinking scale and test the sensitivity to the estimated terminal time.
4. Save matched slices of field and constraint residuals, curvature components, stress and entropy histories, null rays and exterior boundary data. Compare the first significant departure with the first domain violation. Inspect sign-changing extrema in echo phase. A log fit through zeros is invalid.

### Acceptance and stopping rules

Classify each trajectory as continued contraction, resolved turnaround, domain exit or inconclusive. Require a resolved sign change of the proper radial velocity with a positive minimum and subsequent expansion of the same regular shell to count a local turnaround. Rule out lapse collapse, shell crossing and boundary artifacts. A finite turnaround alone supplies no globally regular core. Export frozen families to SF-6 and SF-7.

## SF-6 — Attractor stability

Does an admissible perturbation amplify or decay over successive contractions?

1. Define a phase section, scale normalization, function space and constraint projection for the full state. Identify gauge, neutral time-translation and scaling modes. Test the projection on pure gauge and deliberately constraint-violating perturbations.
2. Construct the return operator by variational evolution and check it with centered finite differences at several amplitudes. Reconcile phase alignment, mesh transfers and independent resolutions. Report spectral estimates, residuals, transient amplification and the domain of each norm. Check whether derivative loss accumulates with echo count.
3. Evolve perturbed families beyond the linear interval. Compare the basin, fitted exponent and rescaled curvature profile with the matched inactive control. Include families sharing an interior with different exteriors.

### Acceptance and stopping rules

Report persistence, changed scaling, an unstable mode, a candidate regular attractor or insufficient evidence. A multiplier whose uncertainty crosses unit modulus is unresolved. A verified growing physical mode refutes attraction in that direction for the specified configuration. Establishing an open basin or excluding singular attractors requires a nonlinear argument beyond sampled spectra.

## SF-7 — Formation, visibility and leakage

When can signals from high-curvature regions reach a distant observer?

1. Keep the early family fixed and vary a later incoming pulse. Check that the common early domain is preserved. Independently validate the GR reference cases $b\le B$, $B<b<C$, $b=C$ and $b>C$. Treat threshold values, their ordering and even their existence as unknowns in ESET. Bracket transitions only after testing monotonicity.
2. Track trapped surfaces and escaping null rays separately. Reconstruct the event horizon using future causal information where available. Record curvature at crossing and the largest visible curvature over past light cones of specified cuts. Include a crossing with zero signed invariant and a large visible peak as a control.
3. Match Bondi frames, time conventions and radiation extraction across radii. Compare news, integrated flux, phase and arrival-time residuals. Separate local harmonic suppression from propagation. Specify the observable, allowed leakage, spin range and total error budget before the sweep.
4. Verify the optical collar, normalization, cut and terminal time hypotheses of Paper II before applying $(U-B)/(c b_*)$. Here $B$ denotes an arrival time, distinct from the formation threshold. Record incomplete sky coverage and right-censored endpoints. A finite extraction time cannot settle whether $U$ is infinite.

### Acceptance and stopping rules

Publish a causal diagram or table for each family, transition brackets, sky-dependent visibility and exterior residuals. Report unknown horizons or terminal cuts explicitly. A resolved excess over a frozen leakage bound fails that exterior claim for that family. Transfer only qualified causal-boundary data to LRE. Cosmological boundaries require their own derivation.

## SF-8 — Global completion and determinism

Which global claims can be proved or disproved for the selected system?

- **Regularity.** State the differentiability class and bound scalar invariants, parallelly propagated tidal components and material fields. A bounded trigger can miss divergent curvature.
- **Completeness.** Analyze extendibility of timelike and null geodesics in the specified development. Track physical proper and affine lengths, caustics and boundaries. Separately prove or refute completeness of future null infinity where defined.
- **Uniqueness.** Fix the entire common past including memory and constraints. State the solution and extension classes, gauge equivalence and allowed boundary data. Seek either a uniqueness argument across the candidate horizon or two inequivalent admissible continuations with identical past data. A deterministic scalar ODE along a prescribed history cannot select between metric extensions.
- **Visibility.** Combine SF-7 with the interior and stability evidence. State whether the conclusion applies to one solution, a family or an open set. Separate concealment from absence of a singularity.

### Acceptance and stopping rules

Keep four independent entries with assumptions, proof location, review status, known counterexamples and unresolved domains. A counterexample rejects the appropriately quantified claim. A finite grid without a counterexample leaves the global claim open. Escalate a proposed scientific decision through Theory-State only after review.

## Delivery sequence and decision rules

| Increment | First reviewable product | Decision before proceeding |
|---|---|---|
| Matched forcing, this PR | Comparison, integral check, first-zero stop, CI replay | Preserve adverse outputs and identify numerical failures before interpreting effects |
| Matching and event geometry | One-sided manufactured traces, source-domain ledger and analytic event fixtures | Select a supported matching or restricted branch |
| Optics and field formulation | Independent beam propagator and a separate principal-symbol dossier | Require SF-4 review before a coupled solver can be used as evidence |
| Spatial evolution | Spherical matter controls followed by independent radiative data and matched histories | Pass convergence, constraint, work and domain checks |
| Stability and exterior | Return maps, critical-pulse sweeps and radiation extraction | Separate unresolved thresholds, unstable modes and excessive leakage |
| Global review | Scoped propositions, counterexamples and proofs for SF-8 | Keep each unresolved proposition open |

Each handoff should include source and test paths, reproducible commands, an immutable result with units and uncertainty, a negative control and a list of claims left open. Preserve graph partitions, historical solvers, calibration data and holdouts. These optional tasks do not block the main background and measurement programme.
