/-
  A.U.T.O. (Automotive Urban Traffic Ontology) Reference Formalization in Lean 4
  Exemplary Lean 4 encoding of TBox & ABox traffic concepts.
-/

-- ====================================================================
-- Minimal Self-Contained DL Formalization (No external dependencies)
-- ====================================================================

namespace AutoMinimal

-- 1. Domain of discourse
axiom Ind : Type

-- 2. TBox Concepts (classes as unary predicates)
axiom Vehicle : Ind → Prop
axiom Passenger_Car : Ind → Prop
axiom Vulnerable_Road_User : Ind → Prop
axiom Pedestrian : Ind → Prop
axiom Bicyclist : Ind → Prop
axiom Urban_Road : Ind → Prop
axiom Driveable_Lane : Ind → Prop
axiom Walkway : Ind → Prop

-- 3. TBox Roles (object properties as binary relations)
axiom is_in_proximity : Ind → Ind → Prop
axiom is_behind : Ind → Ind → Prop
axiom is_left_of : Ind → Ind → Prop
axiom is_right_of : Ind → Ind → Prop
axiom is_near : Ind → Ind → Prop
axiom sfContains : Ind → Ind → Prop
axiom sfDisjoint : Ind → Ind → Prop
axiom has_intersecting_path : Ind → Ind → Prop

-- 4. TBox Axioms: Subsumption (SubClassOf)
axiom ax_passenger_car_vehicle : ∀ x : Ind, Passenger_Car x → Vehicle x
axiom ax_pedestrian_vru : ∀ x : Ind, Pedestrian x → Vulnerable_Road_User x
axiom ax_bicyclist_vru : ∀ x : Ind, Bicyclist x → Vulnerable_Road_User x

-- 5. TBox Axioms: Disjointness
axiom ax_disjoint_car_pedestrian : ∀ x : Ind, ¬ (Passenger_Car x ∧ Pedestrian x)

-- 6. ABox Facts: Snapshot i = 0
axiom veh1 : Ind
axiom veh2 : Ind
axiom pedestrian1 : Ind

axiom fact_veh1_car : Passenger_Car veh1
axiom fact_veh2_car : Passenger_Car veh2
axiom fact_ped1_pedestrian : Pedestrian pedestrian1
axiom fact_prox : is_in_proximity veh1 pedestrian1

-- 7. Entailment Theorem 1: Instance Subsumption (veh1 is a Vehicle)
theorem thm_veh1_is_vehicle : Vehicle veh1 := by
  exact ax_passenger_car_vehicle veh1 fact_veh1_car

-- 8. Entailment Theorem 2: Instance Subsumption (pedestrian1 is a VRU)
theorem thm_ped1_is_vru : Vulnerable_Road_User pedestrian1 := by
  exact ax_pedestrian_vru pedestrian1 fact_ped1_pedestrian

-- 9. Entailment Theorem 3: Joint Condition (Vehicle, VRU, Proximity)
theorem thm_vehicle_vru_proximity :
    Vehicle veh1 ∧ Vulnerable_Road_User pedestrian1 ∧ is_in_proximity veh1 pedestrian1 := by
  refine ⟨?_, ?_, fact_prox⟩
  · exact ax_passenger_car_vehicle veh1 fact_veh1_car
  · exact ax_pedestrian_vru pedestrian1 fact_ped1_pedestrian

-- 10. Entailment Theorem 4: Disjointness entails veh1 is not a Pedestrian
theorem thm_veh1_not_pedestrian : ¬ Pedestrian veh1 := by
  intro h_ped
  have h_disj := ax_disjoint_car_pedestrian veh1
  exact h_disj ⟨fact_veh1_car, h_ped⟩

end AutoMinimal
