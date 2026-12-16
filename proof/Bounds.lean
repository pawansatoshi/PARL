-- Standalone arithmetic and counting lemmas, Lean 4.36.0. No Mathlib imports.
namespace PARL

def scoreAtLeast (p q b : Nat) : Prop :=
  (q-p)^12800 * 2^b ≤ q^12800

-- Raise the positive score inequality to its hundredth power.
theorem quarterScore : scoreAtLeast 1 4 5312 ∧ ¬scoreAtLeast 1 4 5313 := by
  unfold scoreAtLeast
  decide +kernel

theorem publishedScore : scoreAtLeast 751 2384 6987 ∧ ¬scoreAtLeast 751 2384 6988 := by
  unfold scoreAtLeast
  decide +kernel

-- Column distance 131073, radius 65536, implies the list has at most one element.
-- a,b are distances to the received word. tri is the Hamming triangle inequality.
theorem noTwo (a b d : Nat) (ha : a ≤ 65536) (hb : b ≤ 65536)
    (tri : d ≤ a+b) (distinct : 131073 ≤ d) : False := by
  omega

-- Integer form of the unique-decoding estimate. Assumes the cited MCA theorem
-- with n=262144 and the single-element list bound. This is NOT ProtocolClaim.
theorem reduction (exceptions listSize : Nat)
    (hmca : exceptions ≤ 262144) (hl : listSize ≤ 1) :
    (exceptions + listSize) * 2^128 ≤ 2130706433^6 := by
  have h : exceptions + listSize ≤ 262145 := Nat.add_le_add hmca hl
  exact Nat.le_trans (Nat.mul_le_mul_right _ h) (by decide +kernel)

-- If singles, pairs, and triples pack N items, a cap T on triples bounds bins.
theorem tripleBound (s p t n m T : Nat)
    (items : n = s+2*p+3*t) (bins : m = s+p+t) (cap : t ≤ T) :
    n ≤ 2*m+T := by omega

theorem wei1Residual (s p t : Nat) (items : 53 = s+2*p+3*t) (cap : t ≤ 6) :
    668 ≤ 644+s+p+t := by omega

theorem wei2 (s p t : Nat) (items : 1003 = s+2*p+3*t) (cap : t ≤ 209) :
    397 ≤ s+p+t := by omega

-- Necessary count for an Elf puzzle, given each step covers at most one new target.
theorem elfCount (covered : Nat → Nat) (start : covered 0 = 0)
    (step : ∀ n, covered (n+1) ≤ covered n + 1) (n : Nat) : covered n ≤ n := by
  induction n with
  | zero => exact Nat.le_of_eq start
  | succ n ih => exact Nat.le_trans (step n) (Nat.succ_le_succ ih)

#print axioms quarterScore
#print axioms publishedScore
#print axioms noTwo
#print axioms reduction
#print axioms tripleBound
#print axioms wei1Residual
#print axioms wei2
#print axioms elfCount
-- Conditional numerical audit of the ArkLib Johnson-range estimate.
-- The input assumptions (MCA and combinatorial counting) are documented separately.
theorem rootBounds :
    7071^2 * 262144 ≤ 131071 * 10000^2 ∧
    131071 * 10000^2 ≤ 7072^2 * 262144 := by decide +kernel

theorem coefficient :
    (221*186199)^2 < 222^2*262144*131071 ∧
    223^2*262144*131071 ≤ (222*186199)^2 ∧
    (222*186198)^2 < 223^2*262144*131071 ∧
    224^2*262144*131071 ≤ (223*186198)^2 := by decide +kernel

theorem listBound (L : Nat)
    (count : L * (186199^2 - 262144*131071) ≤ 262144*(186199-131071)) :
    L ≤ 46 := by
  change L * 310591377 ≤ 14451474432 at count
  omega

def costNum (j a : Nat) := 10000 * (262144^2 * j^5 + 24*j*(262144-a+1)*131071)

theorem johnsonBudget :
    (costNum 445 186199 + 46*48*131071*7071) * 2^128 ≤
      48*131071*7071*2130706433^6 := by
  unfold costNum
  decide +kernel

-- Even a lower bound on this particular sufficient expression is too large
-- one grid point away. This does not imply actual unsoundness.
theorem adjacentBudget :
    48*131071*7072*2130706433^6 < costNum 447 186198 * 2^128 := by
  unfold costNum
  decide +kernel

theorem johnsonScore :
    scoreAtLeast 75945 262144 6316 ∧ ¬scoreAtLeast 75945 262144 6317 := by
  unfold scoreAtLeast
  decide +kernel

#print axioms rootBounds
#print axioms coefficient
#print axioms listBound
#print axioms johnsonBudget
#print axioms adjacentBudget
#print axioms johnsonScore
end PARL
