# Defensive soundness audit

Checked 16 December 2026 with Lean 4.36.0, commit 611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9. The [audit log](../reports/resume/lean-audit.txt) covers 21 standalone theorems. None use placeholders, native evaluation or additional axioms. The only dependencies reported are propext and Quot.sound. The proofs concern arithmetic, counting implications and a conditional reduction. They do not instantiate the competition's ProtocolClaim.

## References and scope

* Arnon, Boneh and Fenzi, [Open Problems in List Decoding and Correlated Agreement](https://eprint.iacr.org/2026/680), 2026, Construction 6.9 and Lemma 6.10. IACR returned 403 for the landing page and PDF. Section references and interpretation here come from the [pinned formalization](https://github.com/Verified-zkEVM/ArkLib/blob/151fd2944b7b7948d73e6d06cc738db5a5660aa0/ArkLib/ProofSystem/ToyProblem/SoundnessBounds.lean) and [one-round reduction](https://github.com/Verified-zkEVM/ArkLib/blob/151fd2944b7b7948d73e6d06cc738db5a5660aa0/ArkLib/ProofSystem/ToyProblem/Spec/SimplifiedIOR.lean). Direct reading of the paper remains incomplete.
* [Frozen target](https://github.com/proximity-prize/proximity-prize/blob/b27f67bcb79bc73eb8877cb07941907b6781889c/ProximityPrize/Benchmark/TargetLower.lean) and [Koala profile](https://github.com/proximity-prize/proximity-prize/blob/b27f67bcb79bc73eb8877cb07941907b6781889c/ProximityPrize/Benchmark/IRSProfile.lean). The README seed is 53.00 at 1/4. The [actual published candidate](https://github.com/proximity-prize/proximity-prize/blob/b27f67bcb79bc73eb8877cb07941907b6781889c/ProximityPrize/SubmissionLower/Solution.lean) declares 69.87 at 751/2384. Our independent checks recover those score inequalities, including the tighter 53.12 at 1/4. We did not recompile that published candidate.
* ArkLib [unique-decoding result](https://github.com/Verified-zkEVM/ArkLib/blob/151fd2944b7b7948d73e6d06cc738db5a5660aa0/ArkLib/Data/CodingTheory/ProximityGap/BCIKS20/EpsCa.lean), [interleaving transport](https://github.com/Verified-zkEVM/ArkLib/blob/151fd2944b7b7948d73e6d06cc738db5a5660aa0/ArkLib/Data/CodingTheory/ProximityGap/Errors.lean), [comparison and finite MCA estimates](https://github.com/Verified-zkEVM/ArkLib/blob/151fd2944b7b7948d73e6d06cc738db5a5660aa0/ArkLib/Data/CodingTheory/ProximityGap/CapacityBounds.lean#L195-L248), and [exact finite definitions](https://github.com/Verified-zkEVM/ArkLib/blob/151fd2944b7b7948d73e6d06cc738db5a5660aa0/ArkLib/Data/CodingTheory/HiddenDerivative/Parameters/Johnson/FiniteBounds.lean#L66-L108).

## Argument

Fix n = 262144, reduced degree D = 131071, field size Q = 2130706433⁶, interleaving 8 and 128 spot checks. The distance is n−D = 131073. Write A for agreement, δ = 1−A/n and ρ = D/n. The protocol asks for admissibility, certified combination error at most 2⁻¹²⁸, and the spot-check objective. Centibits B satisfy

    A^12800 · 2^B ≤ n^12800.

This is exactly the positive real inequality raised to the hundredth power. At radius 1/4, two distinct words at distance ≤65536 from a common point would violate minimum distance by the triangle inequality. Thus the stacked list has size at most one. Assuming the published unique-decoding MCA bound n/Q and interleaving transport, the combination error is bounded by (n+1)/Q ≤ 2⁻¹²⁸.

For a stacked list of L distinct words, select exactly A agreement coordinates per word. Distinct words agree in at most D columns because some component polynomial differs and has degree at most D. Let tᵢ count selected words in column i. Then Σ tᵢ = L A and Σ tᵢ(tᵢ−1) ≤ L(L−1)D by counting ordered pairs. Cauchy–Schwarz gives

    (L A)² ≤ n Σ tᵢ² ≤ n (L A + L(L−1)D).

If L is positive and A² > nD, divide by L and rearrange to obtain L ≤ floor(n(A−D)/(A²−nD)). The zero case is immediate. The Lean listCap lemma implements the last implication at A = 185379.

The earlier comparison estimate in Bounds.lean uses the larger multiplicity ceil(√ρ / η), η = A/n−√ρ, floored at 3. It gives 6316 centibits, or 63.16 bits. The sharper published DKT26 finite expression in finite.py instead takes

    m = max(3, ceil(√ρ / (2η)))
    t = m + 1/2
    μ = ceil(t / √ρ) − 1
    h = ceil(t² / (3ρ)) − 1
    E₀ = (2μ−1)h + (n−D)(h+μ+4Dμh)/(A−D) + (n−D−1)μ.

The threshold for m is equivalent to (2mA)² ≥ (2m+1)² nD. To compute an integer strictly smaller than a positive rational square root, subtract one from its integer numerator before floor division and integer square root. For h use the corresponding floor without the square root.

We evaluated the 16 integral agreements from 185364 through 185379. The first sufficient one has δ = 76765/262144, m = 5827, μ = 8241, h = 22640010, L ≤ 2414 and E₀ = 12821447572170566217339/54308. The inequality (E₀ + 2414)·2¹²⁸ ≤ Q holds. At 185378 this particular estimate alone exceeds the budget. That failure says nothing about actual soundness at the neighboring point. Exact exponent comparison yields **63.98 bits**, an improvement of 0.82 bits over the earlier local estimate. These quantities are spot-check objectives, not end-to-end security levels or leaderboard results.

## Verification boundary

[Finite.lean](Finite.lean) checks the parameter inequalities, list-size implication, scaled exception count, budget, adjacent failure, centibit rounding and conditional implication from exception and list counts to the winning count. [Bounds.lean](Bounds.lean) covers the other numerical checks. The following work is still required for a complete official lower certificate.

1. Compile the protected lower target and exact locked dependencies. Use the unmodified target on b27f67b. All 15 pinned package revisions were obtained here. Two incremental CPU-limited Lake windows of 100 and 160 seconds ended before the target compiled. The second exited 124 during dependency compilation. Generated files remain in the local framework checkout for resumption. No official Comparator or external verifier acceptance occurred.
2. Instantiate the scalar theorem rs_mcaError_le_johnsonExceptionCount and mcaError_interleaved_eq at the given profile. Prove the square-root, ceiling, finite-field and coercion bridges inside the official namespaces.
3. Formalize the incidence count for the stacked list and connect it to Code.Lambda. Bind the resulting upper bound directly to certifiedGammaError, which is stronger than merely bounding a winning set. Transport the integer score proof to NNReal.rpow and verify admissibility.
4. Audit the full transitive axiom closure and protected target. The existing public result is stronger, so the local calculation gives no reason to submit.

The commands to resume a local target build in the pinned external framework checkout are equivalent to setting LEAN_NUM_THREADS=2 and running `timeout 160 lake build +ProximityPrize.Benchmark.TargetLower:olean` with the pinned Lean and Lake on PATH. Reuse the checkout and its .lake directory. Check space before expanding the time budget.
