-- ====================================================================
-- Lean 4 Formalization of Ontology
-- Generated on: 2026-09-11T01:25:21.041728
-- Mode: minimal
-- ====================================================================

namespace AutoScenario

-- Domain of Individuals
axiom Ind : Type

-- === TBox: Class Concepts ===
axiom Broken_Light_Sign : Ind → Prop
axiom Crossing : Ind → Prop
axiom Divider_Lane : Ind → Prop
axiom Driveable_Lane : Ind → Prop
axiom Driver : Ind → Prop
axiom Geometry : Ind → Prop
axiom Line_Marker : Ind → Prop
axiom Passenger_Car : Ind → Prop
axiom Pedestrian : Ind → Prop
axiom Pedestrian_Ford : Ind → Prop
axiom Urban_Road : Ind → Prop
axiom Vehicle_Traffic_Light : Ind → Prop
axiom Wait_Line : Ind → Prop
axiom Walkway : Ind → Prop
axiom XCrossingDriver : Ind → Prop

-- === TBox: Object Properties (Roles) ===
axiom connects : Ind → Ind → Prop
axiom drives : Ind → Ind → Prop
axiom hasGeometry : Ind → Ind → Prop
axiom has_road : Ind → Ind → Prop
axiom has_small_distance : Ind → Ind → Prop
axiom has_successor_lane : Ind → Ind → Prop
axiom is_behind : Ind → Ind → Prop
axiom is_in_front_of : Ind → Ind → Prop
axiom is_in_proximity : Ind → Ind → Prop
axiom is_lane_left_of : Ind → Ind → Prop
axiom is_lane_parallel_to : Ind → Ind → Prop
axiom is_lane_right_of : Ind → Ind → Prop
axiom is_left_of : Ind → Ind → Prop
axiom is_near : Ind → Ind → Prop
axiom is_properly_left_of : Ind → Ind → Prop
axiom is_properly_right_of : Ind → Ind → Prop
axiom is_right_of : Ind → Ind → Prop
axiom sfContains : Ind → Ind → Prop
axiom sfDisjoint : Ind → Ind → Prop
axiom sfIntersects : Ind → Ind → Prop
axiom sfOverlaps : Ind → Ind → Prop
axiom sfTouches : Ind → Ind → Prop
axiom sfWithin : Ind → Ind → Prop

-- === TBox Axioms ===

-- === ABox: Individuals ===
axiom crossing1 : Ind
axiom divider_lane1 : Ind
axiom divider_lane2 : Ind
axiom divider_lane3 : Ind
axiom divider_lane4 : Ind
axiom driveable_lane1 : Ind
axiom driveable_lane10 : Ind
axiom driveable_lane11 : Ind
axiom driveable_lane12 : Ind
axiom driveable_lane13 : Ind
axiom driveable_lane14 : Ind
axiom driveable_lane15 : Ind
axiom driveable_lane16 : Ind
axiom driveable_lane2 : Ind
axiom driveable_lane3 : Ind
axiom driveable_lane4 : Ind
axiom driveable_lane5 : Ind
axiom driveable_lane6 : Ind
axiom driveable_lane7 : Ind
axiom driveable_lane8 : Ind
axiom driveable_lane9 : Ind
axiom geometry1 : Ind
axiom geometry10 : Ind
axiom geometry11 : Ind
axiom geometry12 : Ind
axiom geometry13 : Ind
axiom geometry14 : Ind
axiom geometry15 : Ind
axiom geometry16 : Ind
axiom geometry17 : Ind
axiom geometry18 : Ind
axiom geometry19 : Ind
axiom geometry2 : Ind
axiom geometry20 : Ind
axiom geometry21 : Ind
axiom geometry22 : Ind
axiom geometry23 : Ind
axiom geometry24 : Ind
axiom geometry25 : Ind
axiom geometry26 : Ind
axiom geometry27 : Ind
axiom geometry28 : Ind
axiom geometry29 : Ind
axiom geometry3 : Ind
axiom geometry30 : Ind
axiom geometry31 : Ind
axiom geometry32 : Ind
axiom geometry33 : Ind
axiom geometry34 : Ind
axiom geometry35 : Ind

-- === ABox Facts: Class Assertions ===
axiom fact_type_divider_lane2_Divider_Lane : Divider_Lane divider_lane2
axiom fact_type_divider_lane4_Divider_Lane : Divider_Lane divider_lane4
axiom fact_type_geometry26_Geometry : Geometry geometry26
axiom fact_type_geometry33_Geometry : Geometry geometry33
axiom fact_type_geometry22_Geometry : Geometry geometry22
axiom fact_type_driveable_lane1_Driveable_Lane : Driveable_Lane driveable_lane1
axiom fact_type_driveable_lane2_Driveable_Lane : Driveable_Lane driveable_lane2
axiom fact_type_geometry10_Geometry : Geometry geometry10
axiom fact_type_driveable_lane9_Driveable_Lane : Driveable_Lane driveable_lane9
axiom fact_type_geometry13_Geometry : Geometry geometry13
axiom fact_type_geometry25_Geometry : Geometry geometry25
axiom fact_type_driveable_lane11_Driveable_Lane : Driveable_Lane driveable_lane11
axiom fact_type_driveable_lane15_Driveable_Lane : Driveable_Lane driveable_lane15
axiom fact_type_driveable_lane12_Driveable_Lane : Driveable_Lane driveable_lane12
axiom fact_type_geometry1_Geometry : Geometry geometry1
axiom fact_type_driveable_lane13_Driveable_Lane : Driveable_Lane driveable_lane13
axiom fact_type_driveable_lane10_Driveable_Lane : Driveable_Lane driveable_lane10
axiom fact_type_geometry31_Geometry : Geometry geometry31
axiom fact_type_geometry15_Geometry : Geometry geometry15
axiom fact_type_driveable_lane5_Driveable_Lane : Driveable_Lane driveable_lane5
axiom fact_type_geometry29_Geometry : Geometry geometry29
axiom fact_type_divider_lane3_Divider_Lane : Divider_Lane divider_lane3
axiom fact_type_divider_lane1_Divider_Lane : Divider_Lane divider_lane1
axiom fact_type_geometry21_Geometry : Geometry geometry21
axiom fact_type_geometry18_Geometry : Geometry geometry18
axiom fact_type_driveable_lane14_Driveable_Lane : Driveable_Lane driveable_lane14
axiom fact_type_driveable_lane16_Driveable_Lane : Driveable_Lane driveable_lane16
axiom fact_type_driveable_lane4_Driveable_Lane : Driveable_Lane driveable_lane4
axiom fact_type_geometry12_Geometry : Geometry geometry12
axiom fact_type_crossing1_Crossing : Crossing crossing1
axiom fact_type_geometry3_Geometry : Geometry geometry3
axiom fact_type_geometry19_Geometry : Geometry geometry19
axiom fact_type_geometry16_Geometry : Geometry geometry16
axiom fact_type_geometry32_Geometry : Geometry geometry32
axiom fact_type_geometry2_Geometry : Geometry geometry2
axiom fact_type_geometry24_Geometry : Geometry geometry24
axiom fact_type_geometry20_Geometry : Geometry geometry20
axiom fact_type_driveable_lane3_Driveable_Lane : Driveable_Lane driveable_lane3
axiom fact_type_driveable_lane6_Driveable_Lane : Driveable_Lane driveable_lane6
axiom fact_type_geometry23_Geometry : Geometry geometry23
axiom fact_type_geometry27_Geometry : Geometry geometry27
axiom fact_type_geometry30_Geometry : Geometry geometry30
axiom fact_type_geometry11_Geometry : Geometry geometry11
axiom fact_type_geometry28_Geometry : Geometry geometry28
axiom fact_type_geometry34_Geometry : Geometry geometry34
axiom fact_type_geometry35_Geometry : Geometry geometry35
axiom fact_type_geometry14_Geometry : Geometry geometry14
axiom fact_type_driveable_lane8_Driveable_Lane : Driveable_Lane driveable_lane8
axiom fact_type_driveable_lane7_Driveable_Lane : Driveable_Lane driveable_lane7
axiom fact_type_geometry17_Geometry : Geometry geometry17

-- === ABox Facts: Object Property Assertions ===
axiom fact_rel_sfIntersects_driveable_lane9_driveable_lane10 : sfIntersects driveable_lane9 driveable_lane10
axiom fact_rel_is_in_proximity_driveable_lane1_driveable_lane2 : is_in_proximity driveable_lane1 driveable_lane2
axiom fact_rel_sfDisjoint_divider_lane2_driveable_lane3 : sfDisjoint divider_lane2 driveable_lane3
axiom fact_rel_is_lane_parallel_to_driveable_lane15_divider_lane2 : is_lane_parallel_to driveable_lane15 divider_lane2
axiom fact_rel_is_lane_left_of_divider_lane3_driveable_lane13 : is_lane_left_of divider_lane3 driveable_lane13
axiom fact_rel_sfWithin_driveable_lane8_driveable_lane8 : sfWithin driveable_lane8 driveable_lane8
axiom fact_rel_sfDisjoint_divider_lane3_driveable_lane9 : sfDisjoint divider_lane3 driveable_lane9
axiom fact_rel_is_in_proximity_driveable_lane10_driveable_lane14 : is_in_proximity driveable_lane10 driveable_lane14
axiom fact_rel_is_lane_left_of_driveable_lane3_driveable_lane8 : is_lane_left_of driveable_lane3 driveable_lane8
axiom fact_rel_sfDisjoint_driveable_lane2_driveable_lane14 : sfDisjoint driveable_lane2 driveable_lane14
axiom fact_rel_sfTouches_driveable_lane12_crossing1 : sfTouches driveable_lane12 crossing1
axiom fact_rel_is_in_proximity_divider_lane2_driveable_lane8 : is_in_proximity divider_lane2 driveable_lane8
axiom fact_rel_is_lane_parallel_to_driveable_lane11_driveable_lane9 : is_lane_parallel_to driveable_lane11 driveable_lane9
axiom fact_rel_sfDisjoint_divider_lane1_driveable_lane8 : sfDisjoint divider_lane1 driveable_lane8
axiom fact_rel_sfDisjoint_driveable_lane14_driveable_lane12 : sfDisjoint driveable_lane14 driveable_lane12
axiom fact_rel_hasGeometry_divider_lane2_geometry21 : hasGeometry divider_lane2 geometry21
axiom fact_rel_is_lane_left_of_divider_lane3_driveable_lane15 : is_lane_left_of divider_lane3 driveable_lane15
axiom fact_rel_is_lane_parallel_to_divider_lane2_driveable_lane8 : is_lane_parallel_to divider_lane2 driveable_lane8
axiom fact_rel_sfIntersects_driveable_lane14_divider_lane4 : sfIntersects driveable_lane14 divider_lane4
axiom fact_rel_is_in_proximity_driveable_lane1_driveable_lane7 : is_in_proximity driveable_lane1 driveable_lane7
axiom fact_rel_sfTouches_driveable_lane7_driveable_lane8 : sfTouches driveable_lane7 driveable_lane8
axiom fact_rel_is_lane_parallel_to_driveable_lane13_driveable_lane7 : is_lane_parallel_to driveable_lane13 driveable_lane7
axiom fact_rel_is_in_proximity_driveable_lane9_driveable_lane16 : is_in_proximity driveable_lane9 driveable_lane16
axiom fact_rel_is_in_proximity_driveable_lane1_driveable_lane5 : is_in_proximity driveable_lane1 driveable_lane5
axiom fact_rel_is_near_divider_lane2_driveable_lane6 : is_near divider_lane2 driveable_lane6
axiom fact_rel_is_lane_parallel_to_driveable_lane13_driveable_lane5 : is_lane_parallel_to driveable_lane13 driveable_lane5
axiom fact_rel_sfContains_driveable_lane1_driveable_lane1 : sfContains driveable_lane1 driveable_lane1
axiom fact_rel_is_in_proximity_driveable_lane10_driveable_lane12 : is_in_proximity driveable_lane10 driveable_lane12
axiom fact_rel_is_near_driveable_lane4_divider_lane1 : is_near driveable_lane4 divider_lane1
axiom fact_rel_sfDisjoint_driveable_lane2_driveable_lane12 : sfDisjoint driveable_lane2 driveable_lane12
axiom fact_rel_is_lane_parallel_to_driveable_lane15_driveable_lane14 : is_lane_parallel_to driveable_lane15 driveable_lane14
axiom fact_rel_sfIntersects_divider_lane1_crossing1 : sfIntersects divider_lane1 crossing1
axiom fact_rel_sfIntersects_driveable_lane2_divider_lane1 : sfIntersects driveable_lane2 divider_lane1
axiom fact_rel_sfDisjoint_driveable_lane16_driveable_lane1 : sfDisjoint driveable_lane16 driveable_lane1
axiom fact_rel_is_lane_parallel_to_driveable_lane14_driveable_lane6 : is_lane_parallel_to driveable_lane14 driveable_lane6
axiom fact_rel_is_in_proximity_driveable_lane13_driveable_lane4 : is_in_proximity driveable_lane13 driveable_lane4
axiom fact_rel_is_lane_parallel_to_driveable_lane5_driveable_lane7 : is_lane_parallel_to driveable_lane5 driveable_lane7
axiom fact_rel_sfIntersects_crossing1_driveable_lane4 : sfIntersects crossing1 driveable_lane4
axiom fact_rel_sfDisjoint_driveable_lane6_driveable_lane3 : sfDisjoint driveable_lane6 driveable_lane3
axiom fact_rel_sfTouches_divider_lane2_driveable_lane6 : sfTouches divider_lane2 driveable_lane6
axiom fact_rel_has_successor_lane_driveable_lane9_driveable_lane4 : has_successor_lane driveable_lane9 driveable_lane4
axiom fact_rel_is_near_driveable_lane5_driveable_lane5 : is_near driveable_lane5 driveable_lane5
axiom fact_rel_sfDisjoint_driveable_lane4_driveable_lane2 : sfDisjoint driveable_lane4 driveable_lane2
axiom fact_rel_is_in_proximity_divider_lane3_driveable_lane6 : is_in_proximity divider_lane3 driveable_lane6
axiom fact_rel_is_in_proximity_crossing1_driveable_lane12 : is_in_proximity crossing1 driveable_lane12
axiom fact_rel_is_lane_parallel_to_divider_lane3_driveable_lane3 : is_lane_parallel_to divider_lane3 driveable_lane3
axiom fact_rel_is_lane_right_of_driveable_lane15_divider_lane3 : is_lane_right_of driveable_lane15 divider_lane3
axiom fact_rel_sfIntersects_driveable_lane13_driveable_lane14 : sfIntersects driveable_lane13 driveable_lane14
axiom fact_rel_sfDisjoint_driveable_lane5_driveable_lane3 : sfDisjoint driveable_lane5 driveable_lane3
axiom fact_rel_is_near_driveable_lane8_crossing1 : is_near driveable_lane8 crossing1
axiom fact_rel_is_lane_right_of_driveable_lane4_divider_lane4 : is_lane_right_of driveable_lane4 divider_lane4
axiom fact_rel_is_near_crossing1_divider_lane2 : is_near crossing1 divider_lane2
axiom fact_rel_is_lane_parallel_to_divider_lane4_driveable_lane13 : is_lane_parallel_to divider_lane4 driveable_lane13
axiom fact_rel_is_near_divider_lane4_crossing1 : is_near divider_lane4 crossing1
axiom fact_rel_sfDisjoint_driveable_lane1_driveable_lane7 : sfDisjoint driveable_lane1 driveable_lane7
axiom fact_rel_is_near_divider_lane4_driveable_lane13 : is_near divider_lane4 driveable_lane13
axiom fact_rel_sfDisjoint_driveable_lane1_driveable_lane5 : sfDisjoint driveable_lane1 driveable_lane5
axiom fact_rel_is_in_proximity_driveable_lane13_driveable_lane2 : is_in_proximity driveable_lane13 driveable_lane2
axiom fact_rel_is_lane_left_of_driveable_lane16_divider_lane1 : is_lane_left_of driveable_lane16 divider_lane1
axiom fact_rel_sfDisjoint_driveable_lane12_driveable_lane4 : sfDisjoint driveable_lane12 driveable_lane4
axiom fact_rel_sfDisjoint_driveable_lane4_driveable_lane7 : sfDisjoint driveable_lane4 driveable_lane7
axiom fact_rel_sfDisjoint_driveable_lane4_driveable_lane5 : sfDisjoint driveable_lane4 driveable_lane5
axiom fact_rel_is_in_proximity_driveable_lane16_driveable_lane14 : is_in_proximity driveable_lane16 driveable_lane14
axiom fact_rel_sfIntersects_driveable_lane10_driveable_lane10 : sfIntersects driveable_lane10 driveable_lane10
axiom fact_rel_sfWithin_driveable_lane1_driveable_lane1 : sfWithin driveable_lane1 driveable_lane1
axiom fact_rel_is_lane_left_of_driveable_lane14_driveable_lane4 : is_lane_left_of driveable_lane14 driveable_lane4
axiom fact_rel_is_lane_parallel_to_driveable_lane5_driveable_lane8 : is_lane_parallel_to driveable_lane5 driveable_lane8
axiom fact_rel_is_in_proximity_driveable_lane11_driveable_lane9 : is_in_proximity driveable_lane11 driveable_lane9
axiom fact_rel_sfDisjoint_driveable_lane1_driveable_lane10 : sfDisjoint driveable_lane1 driveable_lane10
axiom fact_rel_is_lane_parallel_to_divider_lane1_driveable_lane12 : is_lane_parallel_to divider_lane1 driveable_lane12
axiom fact_rel_sfIntersects_driveable_lane6_crossing1 : sfIntersects driveable_lane6 crossing1
axiom fact_rel_is_near_divider_lane4_driveable_lane15 : is_near divider_lane4 driveable_lane15
axiom fact_rel_is_near_driveable_lane13_divider_lane4 : is_near driveable_lane13 divider_lane4
axiom fact_rel_is_in_proximity_driveable_lane4_divider_lane4 : is_in_proximity driveable_lane4 divider_lane4
axiom fact_rel_sfDisjoint_driveable_lane3_driveable_lane1 : sfDisjoint driveable_lane3 driveable_lane1
axiom fact_rel_is_in_proximity_driveable_lane15_driveable_lane9 : is_in_proximity driveable_lane15 driveable_lane9
axiom fact_rel_is_in_proximity_driveable_lane3_divider_lane2 : is_in_proximity driveable_lane3 divider_lane2
axiom fact_rel_sfTouches_crossing1_divider_lane2 : sfTouches crossing1 divider_lane2
axiom fact_rel_sfDisjoint_driveable_lane14_driveable_lane16 : sfDisjoint driveable_lane14 driveable_lane16
axiom fact_rel_sfDisjoint_driveable_lane13_driveable_lane4 : sfDisjoint driveable_lane13 driveable_lane4
axiom fact_rel_is_in_proximity_driveable_lane4_divider_lane1 : is_in_proximity driveable_lane4 divider_lane1
axiom fact_rel_sfDisjoint_driveable_lane5_driveable_lane10 : sfDisjoint driveable_lane5 driveable_lane10
axiom fact_rel_sfIntersects_crossing1_driveable_lane7 : sfIntersects crossing1 driveable_lane7
axiom fact_rel_sfIntersects_crossing1_driveable_lane5 : sfIntersects crossing1 driveable_lane5
axiom fact_rel_is_near_divider_lane3_driveable_lane10 : is_near divider_lane3 driveable_lane10
axiom fact_rel_sfIntersects_driveable_lane5_crossing1 : sfIntersects driveable_lane5 crossing1
axiom fact_rel_is_near_crossing1_driveable_lane14 : is_near crossing1 driveable_lane14
axiom fact_rel_is_in_proximity_driveable_lane16_driveable_lane12 : is_in_proximity driveable_lane16 driveable_lane12
axiom fact_rel_sfDisjoint_driveable_lane12_driveable_lane2 : sfDisjoint driveable_lane12 driveable_lane2
axiom fact_rel_is_in_proximity_driveable_lane10_driveable_lane16 : is_in_proximity driveable_lane10 driveable_lane16
axiom fact_rel_is_lane_left_of_driveable_lane8_divider_lane3 : is_lane_left_of driveable_lane8 divider_lane3
axiom fact_rel_is_lane_right_of_driveable_lane15_driveable_lane12 : is_lane_right_of driveable_lane15 driveable_lane12
axiom fact_rel_sfTouches_crossing1_divider_lane3 : sfTouches crossing1 divider_lane3
axiom fact_rel_is_near_driveable_lane1_divider_lane1 : is_near driveable_lane1 divider_lane1
axiom fact_rel_sfIntersects_crossing1_driveable_lane10 : sfIntersects crossing1 driveable_lane10
axiom fact_rel_sfWithin_crossing1_crossing1 : sfWithin crossing1 crossing1
axiom fact_rel_is_lane_right_of_divider_lane4_driveable_lane11 : is_lane_right_of divider_lane4 driveable_lane11
axiom fact_rel_sfDisjoint_driveable_lane5_driveable_lane8 : sfDisjoint driveable_lane5 driveable_lane8
axiom fact_rel_sfDisjoint_driveable_lane13_driveable_lane2 : sfDisjoint driveable_lane13 driveable_lane2
axiom fact_rel_is_near_crossing1_driveable_lane12 : is_near crossing1 driveable_lane12
axiom fact_rel_sfDisjoint_driveable_lane15_divider_lane2 : sfDisjoint driveable_lane15 divider_lane2
axiom fact_rel_is_lane_parallel_to_driveable_lane6_divider_lane2 : is_lane_parallel_to driveable_lane6 divider_lane2
axiom fact_rel_is_in_proximity_driveable_lane3_driveable_lane14 : is_in_proximity driveable_lane3 driveable_lane14
axiom fact_rel_sfTouches_crossing1_driveable_lane14 : sfTouches crossing1 driveable_lane14
axiom fact_rel_has_successor_lane_driveable_lane1_driveable_lane12 : has_successor_lane driveable_lane1 driveable_lane12
axiom fact_rel_is_near_driveable_lane6_divider_lane2 : is_near driveable_lane6 divider_lane2
axiom fact_rel_sfContains_driveable_lane11_driveable_lane11 : sfContains driveable_lane11 driveable_lane11
axiom fact_rel_is_lane_left_of_driveable_lane11_driveable_lane13 : is_lane_left_of driveable_lane11 driveable_lane13
axiom fact_rel_is_lane_parallel_to_driveable_lane9_driveable_lane2 : is_lane_parallel_to driveable_lane9 driveable_lane2
axiom fact_rel_is_in_proximity_driveable_lane2_driveable_lane1 : is_in_proximity driveable_lane2 driveable_lane1
axiom fact_rel_sfDisjoint_driveable_lane11_driveable_lane9 : sfDisjoint driveable_lane11 driveable_lane9
axiom fact_rel_is_lane_parallel_to_driveable_lane15_driveable_lane16 : is_lane_parallel_to driveable_lane15 driveable_lane16
axiom fact_rel_sfDisjoint_driveable_lane9_driveable_lane15 : sfDisjoint driveable_lane9 driveable_lane15
axiom fact_rel_sfDisjoint_driveable_lane15_divider_lane3 : sfDisjoint driveable_lane15 divider_lane3
axiom fact_rel_is_lane_left_of_driveable_lane7_driveable_lane11 : is_lane_left_of driveable_lane7 driveable_lane11
axiom fact_rel_is_in_proximity_crossing1_driveable_lane16 : is_in_proximity crossing1 driveable_lane16
axiom fact_rel_is_in_proximity_divider_lane4_crossing1 : is_in_proximity divider_lane4 crossing1
axiom fact_rel_sfDisjoint_driveable_lane4_divider_lane4 : sfDisjoint driveable_lane4 divider_lane4
axiom fact_rel_sfIntersects_divider_lane3_driveable_lane11 : sfIntersects divider_lane3 driveable_lane11
axiom fact_rel_is_near_driveable_lane15_driveable_lane16 : is_near driveable_lane15 driveable_lane16
axiom fact_rel_is_in_proximity_divider_lane4_driveable_lane13 : is_in_proximity divider_lane4 driveable_lane13
axiom fact_rel_is_in_proximity_divider_lane4_driveable_lane11 : is_in_proximity divider_lane4 driveable_lane11
axiom fact_rel_is_lane_parallel_to_driveable_lane1_driveable_lane9 : is_lane_parallel_to driveable_lane1 driveable_lane9
axiom fact_rel_sfDisjoint_driveable_lane13_driveable_lane7 : sfDisjoint driveable_lane13 driveable_lane7
axiom fact_rel_is_lane_parallel_to_driveable_lane2_driveable_lane1 : is_lane_parallel_to driveable_lane2 driveable_lane1
axiom fact_rel_sfDisjoint_driveable_lane4_divider_lane1 : sfDisjoint driveable_lane4 divider_lane1
axiom fact_rel_sfDisjoint_driveable_lane13_driveable_lane5 : sfDisjoint driveable_lane13 driveable_lane5
axiom fact_rel_sfContains_crossing1_crossing1 : sfContains crossing1 crossing1
axiom fact_rel_is_in_proximity_divider_lane2_divider_lane2 : is_in_proximity divider_lane2 divider_lane2
axiom fact_rel_is_lane_left_of_driveable_lane11_driveable_lane15 : is_lane_left_of driveable_lane11 driveable_lane15
axiom fact_rel_is_lane_left_of_driveable_lane8_driveable_lane12 : is_lane_left_of driveable_lane8 driveable_lane12
axiom fact_rel_is_lane_parallel_to_driveable_lane4_driveable_lane9 : is_lane_parallel_to driveable_lane4 driveable_lane9
axiom fact_rel_is_near_driveable_lane2_driveable_lane1 : is_near driveable_lane2 driveable_lane1
axiom fact_rel_sfTouches_crossing1_driveable_lane12 : sfTouches crossing1 driveable_lane12
axiom fact_rel_sfTouches_driveable_lane10_crossing1 : sfTouches driveable_lane10 crossing1
axiom fact_rel_sfDisjoint_driveable_lane7_driveable_lane14 : sfDisjoint driveable_lane7 driveable_lane14
axiom fact_rel_is_in_proximity_divider_lane4_driveable_lane15 : is_in_proximity divider_lane4 driveable_lane15
axiom fact_rel_is_in_proximity_driveable_lane13_divider_lane4 : is_in_proximity driveable_lane13 divider_lane4
axiom fact_rel_sfDisjoint_driveable_lane15_driveable_lane14 : sfDisjoint driveable_lane15 driveable_lane14
axiom fact_rel_is_in_proximity_divider_lane2_divider_lane3 : is_in_proximity divider_lane2 divider_lane3
axiom fact_rel_is_lane_parallel_to_driveable_lane6_driveable_lane14 : is_lane_parallel_to driveable_lane6 driveable_lane14
axiom fact_rel_sfTouches_driveable_lane7_divider_lane2 : sfTouches driveable_lane7 divider_lane2
axiom fact_rel_is_lane_right_of_driveable_lane11_driveable_lane6 : is_lane_right_of driveable_lane11 driveable_lane6
axiom fact_rel_is_in_proximity_driveable_lane13_divider_lane1 : is_in_proximity driveable_lane13 divider_lane1
axiom fact_rel_is_lane_parallel_to_driveable_lane16_driveable_lane15 : is_lane_parallel_to driveable_lane16 driveable_lane15
axiom fact_rel_sfDisjoint_divider_lane1_driveable_lane9 : sfDisjoint divider_lane1 driveable_lane9
axiom fact_rel_sfDisjoint_driveable_lane14_driveable_lane1 : sfDisjoint driveable_lane14 driveable_lane1
axiom fact_rel_sfIntersects_divider_lane1_driveable_lane2 : sfIntersects divider_lane1 driveable_lane2
axiom fact_rel_sfDisjoint_driveable_lane7_driveable_lane12 : sfDisjoint driveable_lane7 driveable_lane12
axiom fact_rel_is_in_proximity_driveable_lane12_crossing1 : is_in_proximity driveable_lane12 crossing1
-- [Truncated remaining facts]

-- === Entailment Queries / Theorems ===
-- Relation Assertion Check: driveable_lane9 sfIntersects driveable_lane10
theorem thm_assert_sfIntersects_driveable_lane9_driveable_lane10 : sfIntersects driveable_lane9 driveable_lane10 := by
  exact fact_rel_sfIntersects_driveable_lane9_driveable_lane10

-- Relation Assertion Check: driveable_lane1 is_in_proximity driveable_lane2
theorem thm_assert_is_in_proximity_driveable_lane1_driveable_lane2 : is_in_proximity driveable_lane1 driveable_lane2 := by
  exact fact_rel_is_in_proximity_driveable_lane1_driveable_lane2

-- Relation Assertion Check: divider_lane3 is_lane_left_of driveable_lane13
theorem thm_assert_is_lane_left_of_divider_lane3_driveable_lane13 : is_lane_left_of divider_lane3 driveable_lane13 := by
  exact fact_rel_is_lane_left_of_divider_lane3_driveable_lane13

-- Relation Assertion Check: driveable_lane10 is_in_proximity driveable_lane14
theorem thm_assert_is_in_proximity_driveable_lane10_driveable_lane14 : is_in_proximity driveable_lane10 driveable_lane14 := by
  exact fact_rel_is_in_proximity_driveable_lane10_driveable_lane14

-- Relation Assertion Check: driveable_lane3 is_lane_left_of driveable_lane8
theorem thm_assert_is_lane_left_of_driveable_lane3_driveable_lane8 : is_lane_left_of driveable_lane3 driveable_lane8 := by
  exact fact_rel_is_lane_left_of_driveable_lane3_driveable_lane8

-- Relation Assertion Check: divider_lane2 is_in_proximity driveable_lane8
theorem thm_assert_is_in_proximity_divider_lane2_driveable_lane8 : is_in_proximity divider_lane2 driveable_lane8 := by
  exact fact_rel_is_in_proximity_divider_lane2_driveable_lane8

end AutoScenario
