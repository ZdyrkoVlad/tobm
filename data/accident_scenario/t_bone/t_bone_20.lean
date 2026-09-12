-- ====================================================================
-- Lean 4 Formalization of Ontology
-- Generated on: 2026-09-12T16:49:40.671598
-- Mode: minimal
-- ====================================================================

namespace Accident_t_bone

-- Domain of Individuals
axiom Ind : Type

-- === TBox: Class Concepts ===
axiom Geometry : Ind → Prop
axiom Lane : Ind → Prop
axiom Passenger_Car : Ind → Prop
axiom Road : Ind → Prop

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
axiom is_properly_left_of : Ind → Ind → Prop
axiom is_right_of : Ind → Ind → Prop
axiom sfContains : Ind → Ind → Prop
axiom sfDisjoint : Ind → Ind → Prop
axiom sfIntersects : Ind → Ind → Prop
axiom sfOverlaps : Ind → Ind → Prop
axiom sfTouches : Ind → Ind → Prop
axiom sfWithin : Ind → Ind → Prop

-- === TBox Axioms ===

-- === ABox: Individuals ===
axiom car_eastbound : Ind
axiom car_northbound : Ind
axiom geometry1 : Ind
axiom geometry2 : Ind
axiom geometry3 : Ind
axiom geometry4 : Ind
axiom geometry5 : Ind
axiom geometry6 : Ind
axiom geometry7 : Ind
axiom geometry8 : Ind
axiom lane1 : Ind
axiom lane2 : Ind
axiom lane3 : Ind
axiom lane4 : Ind
axiom road1 : Ind
axiom road2 : Ind

-- === ABox Facts: Class Assertions ===
axiom fact_type_lane1_Lane : Lane lane1
axiom fact_type_road2_Road : Road road2
axiom fact_type_road1_Road : Road road1
axiom fact_type_lane2_Lane : Lane lane2
axiom fact_type_geometry5_Geometry : Geometry geometry5
axiom fact_type_geometry6_Geometry : Geometry geometry6
axiom fact_type_geometry7_Geometry : Geometry geometry7
axiom fact_type_lane3_Lane : Lane lane3
axiom fact_type_geometry1_Geometry : Geometry geometry1
axiom fact_type_geometry2_Geometry : Geometry geometry2
axiom fact_type_geometry8_Geometry : Geometry geometry8
axiom fact_type_car_northbound_Passenger_Car : Passenger_Car car_northbound
axiom fact_type_geometry3_Geometry : Geometry geometry3
axiom fact_type_lane4_Lane : Lane lane4
axiom fact_type_geometry4_Geometry : Geometry geometry4
axiom fact_type_car_eastbound_Passenger_Car : Passenger_Car car_eastbound

-- === ABox Facts: Object Property Assertions ===
axiom fact_rel_sfIntersects_road1_road2 : sfIntersects road1 road2
axiom fact_rel_hasGeometry_road2_geometry4 : hasGeometry road2 geometry4
axiom fact_rel_is_in_proximity_lane3_lane1 : is_in_proximity lane3 lane1
axiom fact_rel_is_in_proximity_road1_car_eastbound : is_in_proximity road1 car_eastbound
axiom fact_rel_is_in_proximity_road1_road1 : is_in_proximity road1 road1
axiom fact_rel_is_near_road1_car_northbound : is_near road1 car_northbound
axiom fact_rel_sfIntersects_road2_road1 : sfIntersects road2 road1
axiom fact_rel_sfIntersects_road1_car_northbound : sfIntersects road1 car_northbound
axiom fact_rel_sfOverlaps_car_northbound_lane3 : sfOverlaps car_northbound lane3
axiom fact_rel_is_near_lane1_lane4 : is_near lane1 lane4
axiom fact_rel_sfContains_lane1_lane1 : sfContains lane1 lane1
axiom fact_rel_is_in_proximity_lane4_road2 : is_in_proximity lane4 road2
axiom fact_rel_sfIntersects_lane1_lane4 : sfIntersects lane1 lane4
axiom fact_rel_sfTouches_lane4_road1 : sfTouches lane4 road1
axiom fact_rel_sfWithin_lane1_road1 : sfWithin lane1 road1
axiom fact_rel_sfIntersects_car_northbound_road1 : sfIntersects car_northbound road1
axiom fact_rel_sfTouches_road1_lane4 : sfTouches road1 lane4
axiom fact_rel_is_in_proximity_lane1_lane3 : is_in_proximity lane1 lane3
axiom fact_rel_is_right_of_lane4_car_eastbound : is_right_of lane4 car_eastbound
axiom fact_rel_is_near_lane2_lane2 : is_near lane2 lane2
axiom fact_rel_sfIntersects_lane2_lane2 : sfIntersects lane2 lane2
axiom fact_rel_has_small_distance_car_eastbound_car_northbound : has_small_distance car_eastbound car_northbound
axiom fact_rel_is_in_proximity_road2_car_northbound : is_in_proximity road2 car_northbound
axiom fact_rel_sfIntersects_car_eastbound_road2 : sfIntersects car_eastbound road2
axiom fact_rel_sfIntersects_road2_lane1 : sfIntersects road2 lane1
axiom fact_rel_is_near_car_northbound_road2 : is_near car_northbound road2
axiom fact_rel_is_near_road2_lane4 : is_near road2 lane4
axiom fact_rel_is_near_lane4_lane2 : is_near lane4 lane2
axiom fact_rel_is_right_of_lane3_car_eastbound : is_right_of lane3 car_eastbound
axiom fact_rel_sfIntersects_lane4_lane3 : sfIntersects lane4 lane3
axiom fact_rel_sfOverlaps_lane1_road2 : sfOverlaps lane1 road2
axiom fact_rel_sfWithin_lane3_lane3 : sfWithin lane3 lane3
axiom fact_rel_sfTouches_lane4_lane1 : sfTouches lane4 lane1
axiom fact_rel_is_near_lane1_car_eastbound : is_near lane1 car_eastbound
-- [Truncated remaining facts]

-- === Entailment Queries / Theorems ===
-- Relation Assertion Check: road1 sfIntersects road2
theorem thm_assert_sfIntersects_road1_road2 : sfIntersects road1 road2 := by
  exact fact_rel_sfIntersects_road1_road2

-- Relation Assertion Check: lane3 is_in_proximity lane1
theorem thm_assert_is_in_proximity_lane3_lane1 : is_in_proximity lane3 lane1 := by
  exact fact_rel_is_in_proximity_lane3_lane1

-- Relation Assertion Check: road1 is_in_proximity car_eastbound
theorem thm_assert_is_in_proximity_road1_car_eastbound : is_in_proximity road1 car_eastbound := by
  exact fact_rel_is_in_proximity_road1_car_eastbound

-- Relation Assertion Check: road1 is_in_proximity road1
theorem thm_assert_is_in_proximity_road1_road1 : is_in_proximity road1 road1 := by
  exact fact_rel_is_in_proximity_road1_road1

-- Relation Assertion Check: road1 is_near car_northbound
theorem thm_assert_is_near_road1_car_northbound : is_near road1 car_northbound := by
  exact fact_rel_is_near_road1_car_northbound

-- Relation Assertion Check: road2 sfIntersects road1
theorem thm_assert_sfIntersects_road2_road1 : sfIntersects road2 road1 := by
  exact fact_rel_sfIntersects_road2_road1

end Accident_t_bone
