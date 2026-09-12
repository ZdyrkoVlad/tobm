-- ====================================================================
-- Lean 4 Formalization of Ontology
-- Generated on: 2026-09-12T16:47:57.516882
-- Mode: minimal
-- ====================================================================

namespace Accident_pedestrian

-- Domain of Individuals
axiom Ind : Type

-- === TBox: Class Concepts ===
axiom Driveable_Lane : Ind → Prop
axiom Geometry : Ind → Prop
axiom Passenger_Car : Ind → Prop
axiom Pedestrian : Ind → Prop
axiom Urban_Road : Ind → Prop
axiom Walkway : Ind → Prop

-- === TBox: Object Properties (Roles) ===
axiom hasGeometry : Ind → Ind → Prop
axiom has_intersecting_path : Ind → Ind → Prop
axiom has_road : Ind → Ind → Prop
axiom has_small_distance : Ind → Ind → Prop
axiom is_behind : Ind → Ind → Prop
axiom is_in_front_of : Ind → Ind → Prop
axiom is_in_proximity : Ind → Ind → Prop
axiom is_left_of : Ind → Ind → Prop
axiom is_near : Ind → Ind → Prop
axiom is_right_of : Ind → Ind → Prop
axiom sfContains : Ind → Ind → Prop
axiom sfDisjoint : Ind → Ind → Prop
axiom sfIntersects : Ind → Ind → Prop
axiom sfOverlaps : Ind → Ind → Prop
axiom sfTouches : Ind → Ind → Prop
axiom sfWithin : Ind → Ind → Prop

-- === TBox Axioms ===

-- === ABox: Individuals ===
axiom driveable_lane1 : Ind
axiom geometry1 : Ind
axiom geometry2 : Ind
axiom geometry3 : Ind
axiom geometry4 : Ind
axiom geometry5 : Ind
axiom geometry6 : Ind
axiom urban_road1 : Ind
axiom vehicle : Ind
axiom vulnerable_pedestrian : Ind
axiom walkway1 : Ind
axiom walkway2 : Ind

-- === ABox Facts: Class Assertions ===
axiom fact_type_urban_road1_Urban_Road : Urban_Road urban_road1
axiom fact_type_walkway1_Walkway : Walkway walkway1
axiom fact_type_vehicle_Passenger_Car : Passenger_Car vehicle
axiom fact_type_geometry5_Geometry : Geometry geometry5
axiom fact_type_geometry3_Geometry : Geometry geometry3
axiom fact_type_vulnerable_pedestrian_Pedestrian : Pedestrian vulnerable_pedestrian
axiom fact_type_geometry1_Geometry : Geometry geometry1
axiom fact_type_driveable_lane1_Driveable_Lane : Driveable_Lane driveable_lane1
axiom fact_type_geometry6_Geometry : Geometry geometry6
axiom fact_type_walkway2_Walkway : Walkway walkway2
axiom fact_type_geometry4_Geometry : Geometry geometry4
axiom fact_type_geometry2_Geometry : Geometry geometry2

-- === ABox Facts: Object Property Assertions ===
axiom fact_rel_hasGeometry_driveable_lane1_geometry3 : hasGeometry driveable_lane1 geometry3
axiom fact_rel_is_near_walkway1_walkway1 : is_near walkway1 walkway1
axiom fact_rel_is_in_proximity_driveable_lane1_vehicle : is_in_proximity driveable_lane1 vehicle
axiom fact_rel_sfDisjoint_vehicle_walkway1 : sfDisjoint vehicle walkway1
axiom fact_rel_is_near_vehicle_vehicle : is_near vehicle vehicle
axiom fact_rel_is_near_vehicle_urban_road1 : is_near vehicle urban_road1
axiom fact_rel_sfWithin_vehicle_vehicle : sfWithin vehicle vehicle
axiom fact_rel_is_in_proximity_driveable_lane1_urban_road1 : is_in_proximity driveable_lane1 urban_road1
axiom fact_rel_sfDisjoint_walkway1_vehicle : sfDisjoint walkway1 vehicle
axiom fact_rel_is_in_proximity_driveable_lane1_walkway2 : is_in_proximity driveable_lane1 walkway2
axiom fact_rel_is_near_driveable_lane1_driveable_lane1 : is_near driveable_lane1 driveable_lane1
axiom fact_rel_is_near_vehicle_walkway2 : is_near vehicle walkway2
axiom fact_rel_is_in_proximity_walkway1_vehicle : is_in_proximity walkway1 vehicle
axiom fact_rel_is_in_proximity_walkway1_urban_road1 : is_in_proximity walkway1 urban_road1
axiom fact_rel_is_in_proximity_walkway2_walkway1 : is_in_proximity walkway2 walkway1
axiom fact_rel_is_behind_urban_road1_vehicle : is_behind urban_road1 vehicle
axiom fact_rel_is_in_proximity_vulnerable_pedestrian_driveable_lane1 : is_in_proximity vulnerable_pedestrian driveable_lane1
axiom fact_rel_is_in_proximity_walkway1_walkway2 : is_in_proximity walkway1 walkway2
axiom fact_rel_is_in_proximity_walkway2_driveable_lane1 : is_in_proximity walkway2 driveable_lane1
axiom fact_rel_is_in_front_of_vulnerable_pedestrian_vehicle : is_in_front_of vulnerable_pedestrian vehicle
axiom fact_rel_is_in_front_of_vehicle_vulnerable_pedestrian : is_in_front_of vehicle vulnerable_pedestrian
axiom fact_rel_sfContains_walkway1_walkway1 : sfContains walkway1 walkway1
axiom fact_rel_sfDisjoint_walkway2_vulnerable_pedestrian : sfDisjoint walkway2 vulnerable_pedestrian
axiom fact_rel_sfTouches_walkway2_driveable_lane1 : sfTouches walkway2 driveable_lane1
axiom fact_rel_sfContains_vehicle_vehicle : sfContains vehicle vehicle
axiom fact_rel_is_near_vulnerable_pedestrian_walkway1 : is_near vulnerable_pedestrian walkway1
axiom fact_rel_sfIntersects_vehicle_vulnerable_pedestrian : sfIntersects vehicle vulnerable_pedestrian
axiom fact_rel_is_near_driveable_lane1_urban_road1 : is_near driveable_lane1 urban_road1
axiom fact_rel_is_left_of_driveable_lane1_vulnerable_pedestrian : is_left_of driveable_lane1 vulnerable_pedestrian
axiom fact_rel_hasGeometry_urban_road1_geometry1 : hasGeometry urban_road1 geometry1
axiom fact_rel_sfDisjoint_walkway2_vehicle : sfDisjoint walkway2 vehicle
axiom fact_rel_is_near_driveable_lane1_walkway2 : is_near driveable_lane1 walkway2
axiom fact_rel_is_in_proximity_vulnerable_pedestrian_vehicle : is_in_proximity vulnerable_pedestrian vehicle
axiom fact_rel_is_in_proximity_vulnerable_pedestrian_urban_road1 : is_in_proximity vulnerable_pedestrian urban_road1
axiom fact_rel_sfIntersects_walkway1_walkway1 : sfIntersects walkway1 walkway1
axiom fact_rel_sfIntersects_driveable_lane1_vulnerable_pedestrian : sfIntersects driveable_lane1 vulnerable_pedestrian
axiom fact_rel_is_in_proximity_vehicle_vulnerable_pedestrian : is_in_proximity vehicle vulnerable_pedestrian
axiom fact_rel_sfContains_driveable_lane1_vulnerable_pedestrian : sfContains driveable_lane1 vulnerable_pedestrian
-- [Truncated remaining facts]

-- === Entailment Queries / Theorems ===
-- Relation Assertion Check: walkway1 is_near walkway1
theorem thm_assert_is_near_walkway1_walkway1 : is_near walkway1 walkway1 := by
  exact fact_rel_is_near_walkway1_walkway1

-- Relation Assertion Check: driveable_lane1 is_in_proximity vehicle
theorem thm_assert_is_in_proximity_driveable_lane1_vehicle : is_in_proximity driveable_lane1 vehicle := by
  exact fact_rel_is_in_proximity_driveable_lane1_vehicle

-- Relation Assertion Check: vehicle is_near vehicle
theorem thm_assert_is_near_vehicle_vehicle : is_near vehicle vehicle := by
  exact fact_rel_is_near_vehicle_vehicle

-- Relation Assertion Check: vehicle is_near urban_road1
theorem thm_assert_is_near_vehicle_urban_road1 : is_near vehicle urban_road1 := by
  exact fact_rel_is_near_vehicle_urban_road1

-- Relation Assertion Check: driveable_lane1 is_in_proximity urban_road1
theorem thm_assert_is_in_proximity_driveable_lane1_urban_road1 : is_in_proximity driveable_lane1 urban_road1 := by
  exact fact_rel_is_in_proximity_driveable_lane1_urban_road1

-- Relation Assertion Check: driveable_lane1 is_in_proximity walkway2
theorem thm_assert_is_in_proximity_driveable_lane1_walkway2 : is_in_proximity driveable_lane1 walkway2 := by
  exact fact_rel_is_in_proximity_driveable_lane1_walkway2

end Accident_pedestrian
