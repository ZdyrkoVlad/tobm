/-
  TemporalRules.lean
  Reusable Metric Temporal Conjunctive Query (MTCQ / LTLf) Rules for Traffic Ontology Benchmark (TOBM / A.U.T.O.).
  
  This library defines:
  1. TrafficModel interface representing discrete temporal traces of traffic scenes.
  2. LTLf / Metric Temporal Logic operators over finite discrete time horizons T.
  3. The 4 benchmark traffic safety and violation rules (queries/01..04.tcq).
-/

-- ====================================================================
-- 1. Traffic Trace Model Interface
-- ====================================================================

/--
  Represents a discrete-time traffic scenario trace over individuals of type `α`.
  `T`: Maximum time step index (trace duration is 0..T).
  `all_individuals`: Finite list of all individuals present in the scene.
  `has_type`: Dynamic or rigid concept membership: class_name -> individual -> time -> Bool.
  `has_rel`: Dynamic or rigid object relation: property_name -> subject -> object -> time -> Bool.
-/
structure TrafficModel (α : Type) where
  T : Nat
  all_individuals : List α
  has_type : String → α → Nat → Bool
  has_rel : String → α → α → Nat → Bool

-- ====================================================================
-- 2. LTLf / Metric Temporal Logic Operators over Finite Horizon T
-- ====================================================================

/-- Globally (G): Predicate P holds at every time step from 0 up to T. -/
def evalGlobally (T : Nat) (P : Nat → Bool) : Bool :=
  (List.range (T + 1)).all P

/-- Eventually (F): Predicate P holds at least once between 0 and T. -/
def evalEventually (T : Nat) (P : Nat → Bool) : Bool :=
  (List.range (T + 1)).any P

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
-- 3. Four Benchmark Traffic Rules (queries/*.tcq)
-- ====================================================================

/--
  Rule 1: queries/01_intersecting_vru.tcq
  "Intersecting vulnerable road user"
  
  Condition:
  - Throughout the trace, x is a Vehicle and v is a Vulnerable_Road_User.
  - At some point, x is in proximity to v, and within 5 to 10 time steps,
    their trajectories intersect (proximity persists until intersection).
-/
def rule_intersecting_vru {α : Type} (m : TrafficModel α) (x v : α) : Bool :=
  evalGlobally m.T (fun t => m.has_type "Vehicle" x t && m.has_type "Vulnerable_Road_User" v t) &&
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
    m.has_type "Moving_Dynamical_Object" x t &&
    m.has_type "Vehicle" x t &&
    m.has_type "Parking_Vehicle" y t &&
    m.all_individuals.any (fun r =>
      (m.has_type "2_Lane_Road" r t || m.has_type "Road" r t || m.has_type "Urban_Road" r t) &&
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
    (m.has_type "Vehicle" x t1 &&
     m.all_individuals.any (fun l1 =>
       m.has_type "Driveable_Lane" l1 t1 &&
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
  evalGlobally m.T (fun t =>
    m.has_type "Vehicle" x t &&
    m.has_type "Driveable_Lane" l1 t &&
    m.has_type "Driveable_Lane" l2 t
  ) &&
  evalEventually m.T (fun t =>
    m.has_rel "sfWithin" x l1 t &&
    evalNext m.T t (fun t_next =>
      evalUntil m.T t_next
        (fun tau => ! (m.all_individuals.any (fun s =>
            m.has_rel "delivers_signal" x s tau &&
            m.has_type "Left_Turn_Signal" s tau)))
        (fun tau => m.has_rel "sfIntersects" x l2 tau)
    )
  )
