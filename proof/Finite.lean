-- Standalone, integer form of the published finite exception recipe.
-- Does not import or redefine the competition target.
namespace PARL.Finite

def n : Nat := 262144
def d : Nat := 131071
def fieldSize : Nat := 2130706433^6
def eligible (a m : Nat) : Prop :=
  (2*m+1)^2 * n * d ≤ (2*m*a)^2

def scaledExceptions (a u h : Nat) : Nat :=
  (a-d)*((2*u-1)*h+(n-d-1)*u)+(n-d)*(h+u+4*d*u*h)

-- These comparisons remove sqrt and ceil in the multiplicity, degree and height.
theorem parameters :
    n*d < 185379^2 ∧ ¬eligible 185379 5826 ∧ eligible 185379 5827 ∧
    8241^2*(4*d) < 11655^2*n ∧ 11655^2*n ≤ 8242^2*(4*d) ∧
    22640010*(12*d) < 11655^2*n ∧ 11655^2*n ≤ 22640011*(12*d) := by
  unfold eligible n d
  decide +kernel

theorem exceptions :
    scaledExceptions 185379 8241 22640010 = 12821447572170566217339 := by
  unfold scaledExceptions n d
  decide +kernel

-- At most L agreements per coordinate. Each list member chooses exactly A
-- agreements. Cauchy and pairwise intersection imply the hypothesis below.
theorem listCap (L : Nat)
    (overlap : (L*185379)^2 ≤ n*(L*185379 + L*(L-1)*d)) : L ≤ 2414 := by
  cases L with
  | zero => exact Nat.zero_le _
  | succ k =>
    change ((k+1)*185379)^2 ≤ 262144*((k+1)*185379+(k+1)*k*131071) at overlap
    rw [Nat.pow_two, Nat.mul_assoc, Nat.mul_assoc (k+1) k,
        ← Nat.mul_add, Nat.mul_left_comm 262144] at overlap
    have h := Nat.le_of_mul_le_mul_left overlap (Nat.succ_pos k)
    omega

theorem budget :
    (12821447572170566217339 + 2414*54308)*2^128 ≤ fieldSize*54308 := by
  unfold fieldSize
  decide +kernel

theorem score :
    185379^12800*2^6398 ≤ n^12800 ∧ n^12800 < 185379^12800*2^6399 := by
  unfold n
  decide +kernel

-- Conditional numerical reduction. E counts exceptional coefficients and
-- W counts winning coefficients. No assumptions are hidden in definitions.
theorem reduction (L E W : Nat)
    (overlap : (L*185379)^2 ≤ n*(L*185379 + L*(L-1)*d))
    (mca : E*54308 ≤ scaledExceptions 185379 8241 22640010)
    (bridge : W ≤ E+L) :
    W*2^128 ≤ fieldSize ∧ 185379^12800*2^6398 ≤ n^12800 := by
  have small := listCap L overlap
  rw [exceptions] at mca
  have h : W*54308 ≤ 12821447572170566217339 + 2414*54308 := by
    exact Nat.le_trans (Nat.mul_le_mul_right _ bridge) (by
      rw [Nat.add_mul]
      exact Nat.add_le_add mca (Nat.mul_le_mul_right _ small))
  have r := Nat.le_trans (Nat.mul_le_mul_right (2^128) h) budget
  rw [Nat.mul_right_comm W] at r
  exact ⟨Nat.le_of_mul_le_mul_right r (by decide), score.1⟩

theorem adjacent :
    ¬eligible 185378 6217 ∧ eligible 185378 6218 ∧
    8794^2*(4*d) < 12437^2*n ∧ 12437^2*n ≤ 8795^2*(4*d) ∧
    25780024*(12*d) < 12437^2*n ∧ 12437^2*n ≤ 25780025*(12*d) ∧
    fieldSize*54307 < scaledExceptions 185378 8794 25780024*2^128 := by
  unfold eligible scaledExceptions fieldSize n d
  decide +kernel

#print axioms parameters
#print axioms exceptions
#print axioms listCap
#print axioms budget
#print axioms score
#print axioms reduction
#print axioms adjacent
end PARL.Finite
