/-
  TrafficRules.lean
  Reusable LTLf / Metric Temporal Logic operators and traffic safety rules
  for the A.U.T.O. traffic ontology benchmark (TOBM).

  This module defines:
  1. TrafficModel interface — discrete temporal traces of traffic scenes.
  2. LTLf operators — Globally, Eventually, Next, Until, Metric Until.
  3. Four benchmark traffic rules (from queries/01..04.tcq).

  All type checks in rules use TBOX-aware `hasTypeWithInheritance` from
  TrafficTBox, so ABox only needs to contain direct type assertions.
-/

import TrafficTBox

-- ====================================================================
-- 1. Traffic Trace Model Interface
-- ====================================================================

/--
  Represents a discrete-time traffic scenario trace over individuals of type `α`.
  `T`: Maximum time step index (trace duration is 0..T).
  `all_individuals`: Finite list of all individuals present in the scene.
  `has_type`: Direct (raw) concept membership: class_name → individual → time → Bool.
              Only contains direct ABox assertions — TBOX inference is done separately.
  `has_rel`: Object property assertion: property_name → subject → object → time → Bool.
-/
structure TrafficModel (α : Type) where
  T : Nat
  all_individuals : List α
  has_type : String → α → Nat → Bool
  has_rel : String → α → α → Nat → Bool

-- ====================================================================
-- 2. TBOX-Aware Type Check Helper
-- ====================================================================

/-- Check if individual `i` has type `className` at time `t`, using TBOX inference.
    This wraps `has_type` with `hasTypeWithInheritance` from TrafficTBox. -/
def checkType {α : Type} (m : TrafficModel α) (className : String) (i : α) (t : Nat) : Bool :=
  TrafficTBox.hasTypeWithInheritance (fun c t' => m.has_type c i t') className t

-- ====================================================================
-- 3. LTLf / Metric Temporal Logic Operators over Finite Horizon T
-- ====================================================================

/-- Globally (G): Predicate P holds at every time step from 0 up to T. -/
def evalGlobally (T : Nat) (P : Nat → Bool) : Bool :=
  (List.range (T + 1)).all P

/-- Eventually (F): Predicate P holds at least once between 0 and T. -/
def evalEventually (T : Nat) (P : Nat → Bool) : Bool :=
  (List.range (T + 1)).any P

/-- Eventually from step `t_start`: Predicate P holds at some time step `t` with `t_start ≤ t ≤ T`. -/
def evalEventuallyFrom (T : Nat) (t_start : Nat) (P : Nat → Bool) : Bool :=
  ((List.range (T + 1)).filter (fun t => t ≥ t_start)).any P

/-- Next (X): Predicate P holds at step t + 1 (if within bounds 0..T). -/
def evalNext (T : Nat) (t : Nat) (P : Nat → Bool) : Bool :=
  if t + 1 ≤ T then P (t + 1) else false

/--
  Until (U): Q holds at some time t2 ≥ t_start, and P holds continuously
  at all time steps from t_start up to t2 - 1.
-/
def evalUntil (T : Nat) (t_start : Nat) (P Q : Nat → Bool) : Bool :=
  let times := (List.range (T + 1)).filter (fun t => t ≥ t_start)
  times.any (fun t2 =>
    Q t2 && ((List.range t2).filter (fun t1 => t1 ≥ t_start)).all P
  )

/--
  Metric Until (U_[a, b]): Q holds at time t2 with (t_start + a) ≤ t2 ≤ (t_start + b),
  and P holds continuously at all time steps from t_start up to t2 - 1.
-/
def evalMetricUntil (a b T : Nat) (t_start : Nat) (P Q : Nat → Bool) : Bool :=
  let t_min := t_start + a
  let t_max := min T (t_start + b)
  let times := (List.range (T + 1)).filter (fun t => t ≥ t_min && t ≤ t_max)
  times.any (fun t2 =>
    Q t2 && ((List.range t2).filter (fun t1 => t1 ≥ t_start)).all P
  )

-- ====================================================================
-- 4. Four Benchmark Traffic Rules (queries/*.tcq)
-- ====================================================================

/--
  Rule 1: queries/01_intersecting_vru.tcq
  "Intersecting vulnerable road user"

  Condition:
  - Throughout the trace, x is a Vehicle and v is a Vulnerable_Road_User.
  - At some point, x is in proximity to v, and within 5 to 10 time steps,
    their trajectories intersect (proximity persists until intersection).

  Uses TBOX: Passenger_Car ⊑ Vehicle, Pedestrian ⊑ VRU, etc.
-/
def rule_intersecting_vru {α : Type} (m : TrafficModel α) (x v : α) : Bool :=
  evalGlobally m.T (fun t =>
    checkType m "Vehicle" x t &&
    checkType m "Vulnerable_Road_User" v t
  ) &&
  evalEventually m.T (fun t =>
    evalMetricUntil 5 10 m.T t
      (fun tau => m.has_rel "is_in_proximity" x v tau)
      (fun tau => m.has_rel "has_intersecting_path" x v tau)
  )

/--
  Rule 2: queries/02_passing_parking_vehicles.tcq
  "Passing of parking vehicles on two-lane roads"

  Condition:
  - x is a moving vehicle on a 2-lane road and y is a parking vehicle.
  - Eventually, y is in front of x, and next:
    x is adjacent to y (in proximity and to the side) until y is behind x.
-/
def rule_passing_parking_vehicles {α : Type} (m : TrafficModel α) (x y : α) : Bool :=
  evalGlobally m.T (fun t =>
    checkType m "Moving_Dynamical_Object" x t &&
    checkType m "Vehicle" x t &&
    checkType m "Parking_Vehicle" y t &&
    m.all_individuals.any (fun r =>
      (checkType m "item_2_Lane_Road" r t ||
       checkType m "Road" r t ||
       checkType m "Urban_Road" r t) &&
      m.has_rel "sfIntersects" r x t)
  ) &&
  evalEventually m.T (fun t =>
    m.has_rel "is_in_front_of" y x t &&
    evalNext m.T t (fun t_next =>
      evalUntil m.T t_next
        (fun tau => m.has_rel "is_in_proximity" x y tau && m.has_rel "is_to_the_side_of" y x tau)
        (fun tau => m.has_rel "is_behind" y x tau)
    )
  )

/--
  Rule 3: queries/03_right_turn.tcq
  "Right turn"

  Condition:
  - Eventually, vehicle x travels in lane l1 where lane l2 is to the right of l1.
  - Subsequently, vehicle x intersects lane l2.
-/
def rule_right_turn {α : Type} (m : TrafficModel α) (x l2 : α) : Bool :=
  evalEventually m.T (fun t1 =>
    (checkType m "Vehicle" x t1 &&
     m.all_individuals.any (fun l1 =>
       checkType m "Driveable_Lane" l1 t1 &&
       m.has_rel "sfIntersects" l1 x t1 &&
       m.has_rel "is_lane_right_of" l2 l1 t1
     )) &&
    evalEventually m.T (fun t2 => m.has_rel "sfIntersects" x l2 t2)
  )

/--
  Rule 4: queries/04_lane_change_no_signal.tcq
  "Lane change without a signal"

  Condition:
  - Vehicle x moves from driveable lane l1 to driveable lane l2.
  - x is within l1, and from the next step, without delivering a left turn signal,
    intersects l2.
-/
def rule_lane_change_no_signal {α : Type} (m : TrafficModel α) (x l1 l2 : α) : Bool :=
  let noLeftSignal (tau : Nat) : Bool :=
    ! (m.all_individuals.any (fun s =>
        m.has_rel "delivers_signal" x s tau &&
        checkType m "Left_Turn_Signal" s tau))
  evalGlobally m.T (fun t =>
    checkType m "Vehicle" x t && !checkType m "Parking_Vehicle" x t &&
    checkType m "Driveable_Lane" l1 t &&
    checkType m "Driveable_Lane" l2 t &&
    m.has_rel "is_lane_left_of" l2 l1 t
  ) &&
  evalEventually m.T (fun t =>
    m.has_rel "sfWithin" x l1 t &&
    noLeftSignal t &&
    evalNext m.T t (fun t_next =>
      evalUntil m.T t_next
        noLeftSignal
        (fun tau => m.has_rel "sfIntersects" x l2 tau && noLeftSignal tau)
    )
  )

-- ====================================================================
-- 5. Parametric Violation & Accident Rules (queries/05..11.tcq)
-- ====================================================================

/--
  Rule 5: queries/05_priority_to_right.tcq
  "Failure to yield to traffic from the right at an uncontrolled crossing"

  Condition:
  - Moving vehicles x and y approach an uncontrolled crossing (`Broken_Light_Sign`).
  - Before x enters the crossing, y approaches in proximity from x's right (`is_right_of y x`).
  - Subsequently, x enters the crossing while y is also in the crossing and within close range (`is_near`).
-/
def rule_priority_to_right {α : Type} (m : TrafficModel α) (x y : α) : Bool :=
  evalGlobally m.T (fun t =>
    checkType m "Vehicle" x t && !checkType m "Parking_Vehicle" x t &&
    checkType m "Vehicle" y t && !checkType m "Parking_Vehicle" y t &&
    m.all_individuals.any (fun bls => checkType m "Broken_Light_Sign" bls t)
  ) &&
  evalEventually m.T (fun t1 =>
    m.has_rel "is_right_of" y x t1 &&
    m.has_rel "is_in_proximity" x y t1 &&
    m.all_individuals.any (fun c =>
      checkType m "Crossing" c t1 &&
      !m.has_rel "sfIntersects" x c t1 &&
      evalEventuallyFrom m.T (t1 + 1) (fun t2 =>
        m.has_rel "sfIntersects" x c t2 &&
        m.has_rel "sfIntersects" y c t2 &&
        m.has_rel "is_near" x y t2
      )
    )
  )

/--
  Rule 6: queries/06_left_turn_across_path.tcq
  "Left turn across oncoming straight vehicle's path (LTAP)"

  Condition:
  - Moving vehicles x and y approach a crossing from opposite directions (`is_in_front_of` each other).
  - Vehicle x signals a left turn before entering the crossing.
  - Subsequently, x enters the crossing across oncoming y's path (`is_near x y`).
-/
def rule_left_turn_across_path {α : Type} (m : TrafficModel α) (x y : α) : Bool :=
  evalGlobally m.T (fun t =>
    checkType m "Vehicle" x t && !checkType m "Parking_Vehicle" x t &&
    checkType m "Vehicle" y t && !checkType m "Parking_Vehicle" y t
  ) &&
  evalEventually m.T (fun t1 =>
    m.has_rel "is_in_front_of" y x t1 &&
    m.has_rel "is_in_front_of" x y t1 &&
    m.all_individuals.any (fun s =>
      m.has_rel "delivers_signal" x s t1 &&
      checkType m "Left_Turn_Signal" s t1
    ) &&
    m.all_individuals.any (fun c =>
      checkType m "Crossing" c t1 &&
      !m.has_rel "sfIntersects" x c t1 &&
      evalEventuallyFrom m.T (t1 + 1) (fun t2 =>
        m.has_rel "sfIntersects" x c t2 &&
        m.has_rel "sfIntersects" y c t2 &&
        m.has_rel "is_near" x y t2
      )
    )
  )

/--
  Rule 7: queries/07_crosswalk_no_yield.tcq
  "Failure to yield to a vulnerable road user on a pedestrian crosswalk"

  Condition:
  - Moving vehicle x (car or bicycle) approaches pedestrian crosswalk cw while VRU v is already on cw.
  - Subsequently, x enters cw while v is still on cw and within close range (`is_near x v`).
-/
def rule_crosswalk_no_yield {α : Type} (m : TrafficModel α) (x v : α) : Bool :=
  evalGlobally m.T (fun t =>
    checkType m "Vehicle" x t && !checkType m "Parking_Vehicle" x t &&
    checkType m "Vulnerable_Road_User" v t
  ) &&
  evalEventually m.T (fun t1 =>
    m.has_rel "is_in_proximity" x v t1 &&
    m.all_individuals.any (fun cw =>
      checkType m "Pedestrian_Crossing" cw t1 &&
      m.has_rel "sfIntersects" v cw t1 &&
      !m.has_rel "sfIntersects" x cw t1 &&
      evalEventuallyFrom m.T (t1 + 1) (fun t2 =>
        m.has_rel "sfIntersects" v cw t2 &&
        m.has_rel "sfIntersects" x cw t2 &&
        m.has_rel "is_near" x v t2
      )
    )
  )

/--
  Rule 8: queries/08_turning_across_bike_lane.tcq
  "Right-turning car cutting across a straight-riding bicycle in a bike lane"

  Condition:
  - Passenger car x approaches bikeway lane bl while bicycle b is riding in bl.
  - Subsequently, x enters bl across b's path (`is_near x b`).
-/
def rule_turning_across_bike_lane {α : Type} (m : TrafficModel α) (x b : α) : Bool :=
  evalGlobally m.T (fun t =>
    checkType m "Passenger_Car" x t &&
    checkType m "Bicycle" b t
  ) &&
  evalEventually m.T (fun t1 =>
    m.has_rel "is_in_proximity" x b t1 &&
    m.all_individuals.any (fun bl =>
      checkType m "Bikeway_Lane" bl t1 &&
      m.has_rel "sfIntersects" b bl t1 &&
      !m.has_rel "sfIntersects" x bl t1 &&
      evalEventuallyFrom m.T (t1 + 1) (fun t2 =>
        m.has_rel "sfIntersects" b bl t2 &&
        m.has_rel "sfIntersects" x bl t2 &&
        m.has_rel "is_near" x b t2
      )
    )
  )

/--
  Rule 9: queries/09_red_light_violation.tcq
  "Entering a signalized crossing across a wait line on a red traffic light"

  Condition:
  - Vehicle x approaches on a driveable lane signed by traffic light tl while tl shows Red_Light.
  - Subsequently, x crosses the Wait_Line and enters the Crossing while tl still shows Red_Light.
-/
def rule_red_light_violation {α : Type} (m : TrafficModel α) (x tl : α) : Bool :=
  evalGlobally m.T (fun t =>
    checkType m "Vehicle" x t && !checkType m "Parking_Vehicle" x t &&
    checkType m "Vehicle_Traffic_Light" tl t
  ) &&
  evalEventually m.T (fun t1 =>
    m.all_individuals.any (fun l =>
      checkType m "Driveable_Lane" l t1 &&
      m.has_rel "sfIntersects" x l t1 &&
      m.has_rel "is_signed_by" l tl t1
    ) &&
    m.all_individuals.any (fun r =>
      checkType m "Red_Light" r t1 &&
      m.has_rel "delivers_signal" tl r t1
    ) &&
    m.all_individuals.any (fun c =>
      checkType m "Crossing" c t1 &&
      !m.has_rel "sfIntersects" x c t1 &&
      evalEventuallyFrom m.T (t1 + 1) (fun t2 =>
        m.all_individuals.any (fun wl =>
          checkType m "Wait_Line" wl t2 &&
          m.has_rel "sfIntersects" x wl t2
        ) &&
        evalEventuallyFrom m.T t2 (fun t3 =>
          m.has_rel "sfIntersects" x c t3 &&
          m.all_individuals.any (fun r =>
            checkType m "Red_Light" r t3 &&
            m.has_rel "delivers_signal" tl r t3
          )
        )
      )
    )
  )

/--
  Rule 10: queries/10_wrong_way_overtaking.tcq
  "Unsafe overtaking into oncoming traffic lane"

  Condition:
  - Moving vehicle x in right lane l1 faces oncoming vehicle y in left oncoming lane l2 (`is_lane_left_of l2 l1`).
  - Subsequently, x crosses into oncoming lane l2 while y occupies l2 at close range (`is_near x y`).
-/
def rule_wrong_way_overtaking {α : Type} (m : TrafficModel α) (x y : α) : Bool :=
  evalGlobally m.T (fun t =>
    checkType m "Vehicle" x t && !checkType m "Parking_Vehicle" x t &&
    checkType m "Vehicle" y t && !checkType m "Parking_Vehicle" y t
  ) &&
  evalEventually m.T (fun t1 =>
    m.all_individuals.any (fun l1 =>
      m.all_individuals.any (fun l2 =>
        checkType m "Driveable_Lane" l1 t1 &&
        checkType m "Driveable_Lane" l2 t1 &&
        m.has_rel "is_lane_left_of" l2 l1 t1 &&
        m.has_rel "sfIntersects" x l1 t1 &&
        !m.has_rel "sfIntersects" x l2 t1 &&
        m.has_rel "sfIntersects" y l2 t1 &&
        evalEventuallyFrom m.T (t1 + 1) (fun t2 =>
          m.has_rel "is_in_front_of" y x t2 &&
          m.has_rel "is_in_front_of" x y t2 &&
          m.has_rel "sfIntersects" x l2 t2 &&
          m.has_rel "sfIntersects" y l2 t2 &&
          m.has_rel "is_near" x y t2
        )
      )
    )
  )

/--
  Rule 11: queries/11_unsafe_following_rear_end.tcq
  "Tailgating / unsafe following distance behind a braking lead vehicle"

  Condition:
  - Moving vehicle x follows lead vehicle y in the same driveable lane (`is_in_front_of y x` and `is_behind x y`).
  - At the same or a later step, y activates its Brake_Light while x fails to keep safe distance (`is_near x y`).
-/
def rule_unsafe_following_rear_end {α : Type} (m : TrafficModel α) (x y : α) : Bool :=
  evalGlobally m.T (fun t =>
    checkType m "Vehicle" x t && !checkType m "Parking_Vehicle" x t &&
    checkType m "Vehicle" y t && !checkType m "Parking_Vehicle" y t
  ) &&
  evalEventually m.T (fun t1 =>
    m.has_rel "is_in_front_of" y x t1 &&
    m.has_rel "is_behind" x y t1 &&
    m.all_individuals.any (fun l =>
      checkType m "Driveable_Lane" l t1 &&
      m.has_rel "sfWithin" x l t1 &&
      m.has_rel "sfWithin" y l t1
    ) &&
    evalEventuallyFrom m.T t1 (fun t2 =>
      m.all_individuals.any (fun bl =>
        checkType m "Brake_Light" bl t2 &&
        m.has_rel "has_part" y bl t2
      ) &&
      m.has_rel "is_near" x y t2
    )
  )
