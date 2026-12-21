# Acceptance Test Traceability Matrix

Spec: `docs/specs/eliquis-storage-lookup.md` (Approved by Founder 2026-12-20)
Test file: `tests/acceptance/test_eliquis_storage_lookup.py`
Golden set: `docs/clinical/golden_sets/eliquis-storage-lookup.csv`

| Criterion | Test(s) | Covers failure cases? | Status |
|---|---|---|---|
| AC-1 | `test_AC_1_exact_brand_name_match_returns_eliquis_tablet` | Yes (verifies approval keys excluded from top-level response) | Written |
| AC-2 | `test_AC_2_generic_name_match_identical_except_query` | N/A (equivalence check; non-matches covered in AC-4/AC-5) | Written |
| AC-3 | `test_AC_3_case_and_surrounding_whitespace_ignored` | N/A (internal whitespace and non-folded Unicode covered in AC-4/AC-6) | Written |
| AC-4 | `test_AC_4_partial_misspelled_and_internal_whitespace_not_found` | Yes | Written |
| AC-5 | `test_AC_5_unknown_names_not_found` | Yes | Written |
| AC-6 | `test_AC_6_no_accent_or_unicode_folding` | Yes | Written |
| AC-7 | `test_AC_7_invalid_input_rejected_safely`, `test_AC_7_max_length_boundary_100_code_points_accepted` | Yes | Written |
| AC-8 | `test_AC_8_multiple_matching_products_ordered_by_product_id` | Yes (input file ordered reverse to verify sorting) | Written |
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
