# Acceptance Test Traceability Matrix

## Feature 1: Eliquis storage lookup (tracer bullet)

Spec: `docs/specs/eliquis-storage-lookup.md` (Approved by Founder 2026-12-20; re-approved as amended 2026-12-21)
Test file: `tests/acceptance/test_eliquis_storage_lookup.py`
Golden set: `docs/clinical/golden_sets/eliquis-storage-lookup.csv`

| Criterion | Test(s) | Covers failure cases? | Status |
|---|---|---|---|
| AC-1 | `test_AC_1_exact_brand_name_match_returns_eliquis_tablet` | Yes (verifies approval keys excluded from top-level response) | Written |
| AC-2 | `test_AC_2_generic_name_match_identical_except_query` | N/A (equivalence check; non-matches covered in AC-4/AC-5) | Written |
| AC-3 | `test_AC_3_case_and_surrounding_whitespace_ignored` | N/A (internal whitespace and non-folded Unicode covered in AC-4/AC-6) | Written |
| AC-4 | `test_AC_4_partial_misspelled_and_internal_whitespace_not_found` | Yes | Written |
| AC-5 | `test_AC_5_unknown_names_not_found` (amended 2026-12-21: `Wegovy` and `Rybelsus` replace `Ozempic` and `semaglutide`) | Yes | Updated |
| AC-6 | `test_AC_6_no_accent_or_unicode_folding` | Yes | Written |
| AC-7 | `test_AC_7_invalid_input_rejected_safely`, `test_AC_7_max_length_boundary_100_code_points_accepted` | Yes | Written |
| AC-8 | `test_AC_8_multiple_matching_products_ordered_by_product_id` (amended 2026-12-21: test data keeps only the 17 `field_entries` its records use) | Yes (input file ordered reverse to verify sorting) | Updated |
| AC-9 | `test_AC_9_json_shows_exact_unopened_storage_fields`, `test_AC_9_page_shows_unopened_storage_labels_and_omits_nulls` | Yes (verifies null fields omit their labels) | Written |
| AC-10 | `test_AC_10_source_link_and_version_shown_in_json_and_page` | N/A (invalid URL rejected at start-up in AC-18) | Written |
| AC-11 | `test_AC_11_current_date_freshness_status_and_no_warning` | Yes (verifies warning absent on current date) | Written |
| AC-12 | `test_AC_12_past_recheck_date_warns_without_withholding`, `test_AC_12_on_recheck_date_boundary_is_current` | Yes | Written |
| AC-13 | `test_AC_13_before_effective_from_warns_without_withholding`, `test_AC_13_effective_until_boundary_and_after_effective_until`, `test_AC_13_combined_reasons_in_fixed_order` | Yes | Written |
| AC-14 | `test_AC_14_landing_page_has_search_form_and_no_results`, `test_AC_14_page_not_found_message` | Yes | Written |
| AC-15 | `test_AC_15_page_escapes_html_and_script_input`, `test_AC_15_page_rejects_invalid_input_safely` | Yes | Written |
| AC-16 | `test_AC_16_custom_version_labels_on_all_api_and_page_responses`, `test_AC_16_default_client_returns_non_empty_version_labels` | Yes (checks not_found and invalid_input responses as well as found) | Written |
| AC-17 | `test_AC_17_api_and_page_lookups_write_structured_log_entry`, `test_AC_17_search_term_never_logged`, `test_AC_17_landing_page_without_name_writes_no_lookup_log` | Yes | Written |
| AC-18 | `test_AC_18_valid_approved_data_and_version_labels_starts`, `test_AC_18_missing_or_malformed_version_labels_refuse_start`, `test_AC_18_missing_data_file_refuses_start`, `test_AC_18_invalid_data_file_structure_and_fields_refuse_start`, `test_AC_18_unapproved_record_or_field_entry_refuses_start`, `test_AC_18_startup_check_precedence_order` | Yes | Written |
| VE-1 | `test_VE_1_unapproved_entry_never_served` | Yes | Written |
| VE-2 | `test_VE_2_values_come_from_data_file_not_code` | Yes | Written |
| VE-3 | `test_VE_3_no_raw_markup_or_stack_traces` | Yes | Written |
| VE-4 | `test_VE_4_answers_traceable_to_startup_version_labels` | Yes | Written |
| VE-5 | `test_VE_5_no_user_free_text_reaches_logs` | Yes | Written |
| VE-6 | `test_VE_6_approval_and_freshness_come_only_from_data_file` | Yes | Written |
| Golden set (GS-001 to GS-017) | `test_golden_set_eliquis_storage_lookup` (17 verified rows loaded dynamically from CSV) | Yes | Written |

---

## Feature 2: After-first-use storage fields (contract change)

Spec: `docs/specs/after-first-use-storage.md` (Approved by Founder 2026-12-21)
Test file: `tests/acceptance/test_after_first_use_storage.py`
Golden set: None (contract change only; adds no clinical values; tests read `docs/clinical/data/storage.json` dynamically)

| Criterion | Test(s) | Covers failure cases? | Status |
|---|---|---|---|
| AC-1 | `test_AC_1_eliquis_json_has_three_null_optional_keys_and_no_other_new_keys` | Yes (verifies exact 15 display keys + `freshness`, no approval or extra keys) | Written |
| AC-2 | `test_AC_2_eliquis_page_unchanged_and_omits_new_labels` | Yes (verifies none of the 3 new page labels appears on Eliquis page) | Written |
| AC-3 | `test_AC_3_data_file_without_optional_keys_starts_and_returns_ac1_result` | Yes (verifies live Eliquis record carries no optional keys and Eliquis-only file starts) | Written |
| AC-4 | `test_AC_4_json_returns_test_copy_with_after_first_use_and_eliquis_with_nulls` | Yes (verifies null optional keys on Eliquis and null duration on test copy) | Written |
| AC-5 | `test_AC_5_page_shows_after_first_use_for_test_copy_and_omits_for_eliquis` | Yes (verifies null duration label omitted and Eliquis block omits all 3 new labels) | Written |
| AC-6 | `test_AC_6_page_shows_non_null_after_first_use_duration` | Yes (verifies Eliquis block still omits all 3 new labels when test copy has duration) | Written |
| AC-7 | `test_AC_7_page_escapes_after_first_use_values_and_user_input` | Yes (XSS probe in all 3 after-first-use fields and in user input) | Written |
| AC-8 | `test_AC_8_after_first_use_follows_record_freshness`, `test_AC_8_only_test_copy_past_recheck_date_warns_without_withholding` | Yes (past re-check date warns without withholding; isolates warning to stale block) | Written |
| AC-9 | `test_AC_9_invalid_after_first_use_data_refuses_start`, `test_AC_9_excerpt_checked_against_after_first_use_statement_only` | Yes (partial group, bad statement, bad excerpts, wrong-statement excerpt, `field_entries` mismatch, malformed optional entry, unknown keys) | Written |
| AC-10 | `test_AC_10_unapproved_optional_field_entry_refuses_start`, `test_AC_10_data_file_invalid_beats_unapproved_optional_field_entry` | Yes (Draft/Expired/Replaced/UNVERIFIED optional entries, plus `data_file_invalid` precedence) | Written |
| AC-11 | `test_AC_11_startup_check_order_unchanged_with_optional_fields` (plus existing Eliquis AC-18 tests) | Yes | Written |
| AC-12 | `test_AC_12_logs_and_version_labels_unchanged_for_after_first_use_results` | Yes (checks exact log keys, `not_reverified_product_ids`, version labels, and that search term is never logged) | Written |
| VE-1 | `test_VE_1_eliquis_regression_api_and_page_with_live_data` (plus full `test_eliquis_storage_lookup.py` suite with amended AC-5 and AC-8) | Yes | Written |
| VE-2 | `test_VE_2_after_first_use_values_come_from_data_file_not_code` | Yes (confirms changed excerpt appears and original range does not appear under `Temperature after first use:`) | Written |
| VE-3 | `test_VE_3_unapproved_optional_field_entry_never_served` | Yes (confirms `started is False`, `error_code == "entry_not_approved"`, and `client is None`) | Written |

---

## Feature 3: Ozempic (semaglutide) injection pen storage

Spec: `docs/specs/ozempic-pen-storage.md` (Gate 1 Approved by Founder 2026-12-21; Gate 2 clinical values and golden set verified by Founder 2026-12-22; re-approved as amended 2026-12-22)
Test file: `tests/acceptance/test_ozempic_pen_storage.py`
Golden set: `docs/clinical/golden_sets/ozempic-pen-storage.csv`

| Criterion | Test(s) | Covers failure cases? | Status |
|---|---|---|---|
| AC-1 | `test_AC_1_exact_brand_name_returns_ozempic_pen` (amended 2026-12-22: uses expected results from live data and selects pen by `product_id`) | Yes (verifies exact 15 display keys + `freshness`, JSON `null`s preserved, and approval keys excluded from top-level of every result) | Updated |
| AC-2 | `test_AC_2_generic_name_identical_to_ac1_except_query` | N/A (equivalence check; non-matches and cross-matches covered in AC-4/AC-5) | Written |
| AC-3 | `test_AC_3_case_and_surrounding_whitespace_ignored` (amended 2026-12-22: uses expected results and selects pen by `product_id`) | N/A (partial/misspelled/excluded names covered in AC-4) | Updated |
| AC-4 | `test_AC_4_excluded_partial_and_misspelled_names_not_found` | Yes | Written |
| AC-5 | `test_AC_5_no_cross_matching_between_eliquis_and_ozempic` (amended 2026-12-22: compares Ozempic searches to expected results and excludes `eliquis-tablet`) | Yes (verifies neither drug cross-matches the other) | Updated |
| AC-6 | `test_AC_6_page_shows_pen_before_and_after_first_use_and_omits_null_labels` (amended 2026-12-22: all checks scoped to `<section data-product-id="ozempic-pen">`) | Yes (verifies null fields omit `Excursions:`, `Light:`, `Moisture:` labels and stale warning is absent inside pen block on current date) | Updated |
| AC-7 | `test_AC_7_json_after_first_use_copied_unchanged_and_non_null` (amended 2026-12-22: selects pen by `product_id`) | Yes (verifies none of the 3 after-first-use fields is `null` and excerpts appear inside the statement) | Updated |
| AC-8 | `test_AC_8_current_date_freshness` (amended 2026-12-22: selects pen by `product_id`) | Yes (verifies `reasons` empty and `warning` is `null` on current date) | Updated |
| AC-9 | `test_AC_9_past_recheck_date_warns_without_withholding`, `test_AC_9_on_recheck_date_boundary_is_current` (amended 2026-12-22: selects pen by `product_id` and scopes page checks to `<section data-product-id="ozempic-pen">`) | Yes (past re-check date warns without withholding; boundary on `recheck_date` stays current inside pen block) | Updated |
| AC-10 | `test_AC_10_before_effective_from_warns_without_withholding` (amended 2026-12-22: selects pen by `product_id` and scopes page checks to `<section data-product-id="ozempic-pen">`) | Yes (before `effective_from` warns without withholding) | Updated |
| AC-11 | `test_AC_11_lookup_writes_one_log_record_with_versions_and_without_search_term` (amended 2026-12-22: checks expected `product_ids` and response-derived `not_reverified_product_ids`) | Yes (verifies search terms never logged and stale pen lookup includes `ozempic-pen` in `not_reverified_product_ids`) | Updated |
| AC-12 | `test_AC_12_unmodified_data_starts_and_unapproved_pen_refuses_start` | Yes (Draft, Expired, Replaced, and UNVERIFIED pen records fail closed with `entry_not_approved` and `client is None`) | Written |
| AC-13 (Golden set OZ-001 to OZ-016) | `test_AC_13_golden_set_ozempic_pen_storage` (16 verified rows loaded dynamically from CSV) | Yes (includes not-found, stale/freshness boundary, and invalid-input rows) | Written |
| VE-1 | `test_VE_1_wrong_product_never_shown` (amended 2026-12-22: compares Ozempic searches to expected results and excludes `eliquis-tablet`) | Yes (verifies AC-4 names never show storage on API/page, AC-5 searches never cross-match, and invalid/malicious input is rejected safely without stack traces) | Updated |
| VE-2 | `test_VE_2_pen_values_come_from_data_file_not_code` (amended 2026-12-22: checks pen result by `product_id` and pen block by `data-product-id`) | Yes (confirms replaced excerpt appears and original duration is absent from the pen's block) | Updated |
| VE-3 | `test_VE_3_eliquis_unchanged_with_pen_record_present` (amended 2026-12-22: reads GS-013 `expected_product_ids` dynamically and selects pen by `product_id`; plus full `test_eliquis_storage_lookup.py` suite) | Yes (verifies Eliquis page omits all 3 after-first-use labels and GS-013 matches live expected results with `ozempic-pen` current) | Updated |

---

## Feature 4: Coverage notice and identifiable result blocks (contract change)

Spec: `docs/specs/coverage-notice.md` (Approved by Founder 2026-12-22)
Test file: `tests/acceptance/test_coverage_notice.py`
Golden set: None (contract change only; adds no clinical values; tests read `docs/clinical/data/storage.json` dynamically)

| Criterion | Test(s) | Covers failure cases? | Status |
|---|---|---|---|
| AC-1 | `test_AC_1_brand_and_generic_eliquis_return_coverage_notice` | N/A (not-found and invalid-input `null` cases covered in AC-3) | Written |
| AC-2 | `test_AC_2_every_live_brand_and_generic_name_returns_coverage_notice` | N/A (covers every live brand and generic name dynamically; failure cases in AC-3) | Written |
| AC-3 | `test_AC_3_not_found_and_invalid_input_return_null_coverage_notice` | Yes (not_found, missing `name`, empty `name`, whitespace-only `name`, and 101-char `name` all return `coverage_notice: null` with no stack trace) | Written |
| AC-4 | `test_AC_4_coverage_notice_does_not_depend_on_data` | N/A (verifies Eliquis-only data yields identical notice on API and page) | Written |
| AC-5 | `test_AC_5_found_page_shows_notice_once_before_and_outside_result_blocks` | Yes (verifies exact tag `<p>`, exact count of 1, outside every `<section data-product-id>`, and before the first result block) | Written |
| AC-6 | `test_AC_6_not_found_invalid_and_landing_pages_omit_notice_and_blocks` | Yes (not-found, invalid empty/too-long, and no-name landing pages omit `#coverage-notice`, notice text, and all result blocks) | Written |
| AC-7 | `test_AC_7_result_blocks_identified_and_ordered_matching_json` | Yes (reverses input records in two-record file to verify ascending `data-product-id` order matching JSON `results`) | Written |
| AC-8 | `test_AC_8_freshness_warning_stays_inside_its_own_product_block` | Yes (past-recheck warning appears only inside `test-copy-a`'s section and not inside `eliquis-tablet`'s section; notice still shown when stale) | Written |
| AC-9 | `test_AC_9_product_result_and_log_record_unchanged_and_notice_not_logged` | Yes (verifies exact 15 display keys + `freshness`, exact 7 log keys across found/not-found/invalid API and page requests, and notice text never logged) | Written |
| AC-10 | `test_AC_10_notice_and_page_values_are_escaped_without_raw_markup` | Yes (verifies no `<`, `>`, or nested tags in `#coverage-notice`, autoescaping active on found page data values, and malicious search input escaped with no notice or blocks) | Written |
| VE-1 | `test_VE_1_every_found_brand_and_generic_answer_carries_notice` | Yes (verifies every live brand and generic name on JSON and page for both current and stale dates, plus safe rejection of malicious inputs) | Written |
| VE-2 | `test_VE_2_adding_a_second_ozempic_product_keeps_pen_result_and_block_isolated` | Yes (adds a second Ozempic product with non-null `Excursions:` and no after-first-use fields to prove `ozempic-pen`'s block stays isolated) | Written |
| VE-3 | `test_VE_3_eliquis_unchanged_apart_from_coverage_notice_and_block_attribute` (plus unmodified `test_eliquis_storage_lookup.py` suite) | Yes (verifies notice text contains no page labels or colons, Eliquis JSON/page unchanged, and null/after-first-use labels remain absent) | Written |
