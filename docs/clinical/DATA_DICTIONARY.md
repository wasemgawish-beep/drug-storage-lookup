# Clinical Data Dictionary: CORE Storage Lookup

Every clinical field and rule the app uses. Nothing clinical may be used in the
app unless it appears here as Approved. The Architect finds and cites the source
for every entry; the Owner opens the source and verifies it before approving.

| Field / rule | Plain-language meaning | Allowed values or format | Source (link + version) | Effective from | Effective until | Status | Verification | Re-check |
|---|---|---|---|---|---|---|---|---|
| eliquis-tablet | Product entry for ELIQUIS (apixaban) tablet, film coated. Covers the record in storage.json whose product_id is eliquis-tablet. Its storage values are copied from the label's Section 16 Storage and Handling statement, which covers the unopened product. This row's Status, Verification, effective dates, and re-check date are copied into that record (entry_status, entry_verification, effective_from, effective_until, recheck_date). The app decides only from that copy and never opens this dictionary. The automatic checks compare the copy with this row. | Exactly one record in docs/clinical/data/storage.json with product_id eliquis-tablet | FDA label on DailyMed: ELIQUIS (apixaban) tablet, film coated (same label also covers the starter pack, tablets for oral suspension, and ELIQUIS SPRINKLE). SET ID e9481622-7cc6-418a-acb6-c5450daae9b0, SPL version 39, effective 2026-08-17, published on DailyMed 2026-11-12, label "Revised: 8/2026". Section 16, Storage and Handling. https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=e9481622-7cc6-418a-acb6-c5450daae9b0 (verbatim quote below the table) | 2026-08-17 | open | Approved | Approved by Founder 2026-12-20 | Every 90 days (labels can change without notice; quarterly is proportionate for a stable room-temperature product in a short trial). Next: 2027-03-20 |
| product_id | Stable key for one product record. Links the record to its product entry in this dictionary. Not a clinical value and never shown as one. | Lowercase letters, digits, and hyphens; unique across storage.json; must equal the Field / rule name of an Approved product entry in this table | Field definition: docs/specs/eliquis-storage-lookup.md (no clinical value; values cite their product entry) | 2026-12-20 | open | Approved | Approved by Founder 2026-12-20 | not needed: defines a format, not a fact about a product; product facts are re-checked on the product entry |
| brand_name | Brand name of the product, as printed on its FDA label. One of the two names a search can match. | Non-empty text, copied as printed on the label, no leading or trailing spaces | Field definition: docs/specs/eliquis-storage-lookup.md. Each value cites its product entry (for eliquis-tablet: the label title "ELIQUIS (apixaban) tablet, film coated") | 2026-12-20 | open | Approved | Approved by Founder 2026-12-20 | not needed: defines a format; the value is re-checked on its product entry |
| generic_name | Established (generic) name of the active ingredient, as printed on the label. The other name a search can match. | Non-empty text, copied as printed on the label, no leading or trailing spaces | Field definition: docs/specs/eliquis-storage-lookup.md. Each value cites its product entry (for eliquis-tablet: "apixaban" in the label title) | 2026-12-20 | open | Approved | Approved by Founder 2026-12-20 | not needed: defines a format; the value is re-checked on its product entry |
| dosage_form | Dosage form of the product, as listed on the label. Shown with every result so a name that matches several products never shows one product's storage under another's name. | Non-empty text, copied from the label's product listing | Field definition: docs/specs/eliquis-storage-lookup.md. Each value cites its product entry (for eliquis-tablet: "tablet, film coated" in the label title) | 2026-12-20 | open | Approved | Approved by Founder 2026-12-20 | not needed: defines a format; the value is re-checked on its product entry |
| storage_statement | The complete storage statement for the unopened product, copied character for character from Section 16 of the label. Always shown, so the user can read the label's own words. | Non-empty text, copied exactly from the label; never paraphrased, shortened, or corrected | Field definition: docs/specs/eliquis-storage-lookup.md. Each value cites its product entry | 2026-12-20 | open | Approved | Approved by Founder 2026-12-20 | not needed: defines a format; the value is re-checked on its product entry |
| storage_temperature_range | The storage temperature range for the unopened product, as worded in the storage statement. | Non-empty text that appears exactly, character for character, inside storage_statement. No numbers are parsed or converted. | Field definition: docs/specs/eliquis-storage-lookup.md. Each value cites its product entry | 2026-12-20 | open | Approved | Approved by Founder 2026-12-20 | not needed: defines a format; the value is re-checked on its product entry |
| storage_excursion | Temperature excursions the label permits, when stated in the same storage statement. | Text that appears exactly inside storage_statement, or null when the statement permits no excursion. Null means the statement is silent; it never means "any temperature is fine." | Field definition: docs/specs/eliquis-storage-lookup.md. Each value cites its product entry | 2026-12-20 | open | Approved | Approved by Founder 2026-12-20 | not needed: defines a format; the value is re-checked on its product entry |
| do_not_freeze | The label's do-not-freeze instruction for the unopened product, when the label gives one. | Text that appears exactly inside storage_statement, or null when the statement has no such instruction. Null never means "freezing is allowed." | Field definition: docs/specs/eliquis-storage-lookup.md. Each value cites its product entry | 2026-12-20 | open | Approved | Approved by Founder 2026-12-20 | not needed: defines a format; the value is re-checked on its product entry |
| protect_from_light | The label's protect-from-light instruction for the unopened product, when the label gives one. | Text that appears exactly inside storage_statement, or null when the statement has no such instruction | Field definition: docs/specs/eliquis-storage-lookup.md. Each value cites its product entry | 2026-12-20 | open | Approved | Approved by Founder 2026-12-20 | not needed: defines a format; the value is re-checked on its product entry |
| protect_from_moisture | The label's protect-from-moisture instruction for the unopened product, when the label gives one. | Text that appears exactly inside storage_statement, or null when the statement has no such instruction | Field definition: docs/specs/eliquis-storage-lookup.md. Each value cites its product entry | 2026-12-20 | open | Approved | Approved by Founder 2026-12-20 | not needed: defines a format; the value is re-checked on its product entry |
| label_url | Link to the FDA label the product's storage values come from. Shown under every answer. | An https:// link to the label (DailyMed set-level page preferred) | Field definition: docs/specs/eliquis-storage-lookup.md. Each value must match the link in its product entry's Source | 2026-12-20 | open | Approved | Approved by Founder 2026-12-20 | not needed: defines a format; the link is re-checked on its product entry |
| label_version | Version of the label the values were copied from. Shown under every answer. | Non-empty text naming the SPL version, its effective date, and the label's "Revised" date | Field definition: docs/specs/eliquis-storage-lookup.md. Each value must match the version in its product entry's Source | 2026-12-20 | open | Approved | Approved by Founder 2026-12-20 | not needed: defines a format; the version is re-checked on its product entry |
| entry_status | Copy of the Status of the record's product entry in this dictionary. The app shows a record only when this says Approved. | Exactly one of Draft, Approved, Expired, Replaced; must equal the product entry's Status | Field definition: docs/specs/eliquis-storage-lookup.md. Copied from this dictionary (no external source) | 2026-12-20 | open | Approved | Approved by Founder 2026-12-20 | not needed: a copy of this dictionary's values; the automatic checks compare the copy with this dictionary |
| entry_verification | Copy of the Verification of the record's product entry. Its date is shown as "Last verified" and in the "Not re-verified since" warning. | Exactly UNVERIFIED or Approved by Founder YYYY-MM-DD; must equal the product entry's Verification | Field definition: docs/specs/eliquis-storage-lookup.md. Copied from this dictionary (no external source) | 2026-12-20 | open | Approved | Approved by Founder 2026-12-20 | not needed: a copy of this dictionary's values; the automatic checks compare the copy with this dictionary |
| effective_from | Copy of the product entry's Effective from date. Before this date the app shows the "Not re-verified" warning. | YYYY-MM-DD; must equal the product entry's Effective from | Field definition: docs/specs/eliquis-storage-lookup.md. Copied from this dictionary (no external source) | 2026-12-20 | open | Approved | Approved by Founder 2026-12-20 | not needed: a copy of this dictionary's values; the automatic checks compare the copy with this dictionary |
| effective_until | Copy of the product entry's Effective until. After this date the app shows the "Not re-verified" warning. | YYYY-MM-DD or open; must equal the product entry's Effective until | Field definition: docs/specs/eliquis-storage-lookup.md. Copied from this dictionary (no external source) | 2026-12-20 | open | Approved | Approved by Founder 2026-12-20 | not needed: a copy of this dictionary's values; the automatic checks compare the copy with this dictionary |
| recheck_date | Copy of the product entry's next re-check date. After this date the app shows the "Not re-verified" warning. | YYYY-MM-DD; must equal the last date written in the product entry's Re-check cell | Field definition: docs/specs/eliquis-storage-lookup.md. Copied from this dictionary (no external source) | 2026-12-20 | open | Approved | Approved by Founder 2026-12-20 | not needed: a copy of this dictionary's values; the automatic checks compare the copy with this dictionary |
| after_first_use_statement | The complete storage statement for the product after its first use (for a pen: after the first injection), copied character for character from Section 16 of the label. Shown under "Storage after first use:". Optional: present only for products whose label gives a separate after-first-use storage paragraph. | Optional group key (ADR-0003): a record has all three after_first_use_* keys or none. When present: non-empty text, copied exactly from the label, no leading or trailing spaces, never null, never paraphrased. When absent the API returns null, meaning the label gives no separate after-first-use storage; it never means "store the same as unopened" or "no limit." | Field definition: docs/specs/after-first-use-storage.md; ADR-0003 (Accepted). Each value cites its product entry | 2026-12-21 | open | Approved | Approved by Founder 2026-12-21 | not needed: defines a format, not a fact about a product; the value is re-checked on its product entry |
| after_first_use_temperature_range | The storage temperature (or temperatures) after first use, as worded in the after-first-use statement. Shown under "Temperature after first use:". | Optional group key (ADR-0003). When the group is present: text that appears exactly, character for character, inside the same record's after_first_use_statement (never checked against storage_statement), or null when that statement gives no temperature. No numbers are parsed or converted. | Field definition: docs/specs/after-first-use-storage.md; ADR-0003 (Accepted). Each value cites its product entry | 2026-12-21 | open | Approved | Approved by Founder 2026-12-21 | not needed: defines a format; the value is re-checked on its product entry |
| after_first_use_duration | How long the label says the product can be stored after first use, as worded in the after-first-use statement (for example a number of days). Shown under "Storage period after first use:". The app never computes a date from it. | Optional group key (ADR-0003). When the group is present: text that appears exactly inside the same record's after_first_use_statement, or null when that statement gives no period. Null never means "no limit." | Field definition: docs/specs/after-first-use-storage.md; ADR-0003 (Accepted). Each value cites its product entry | 2026-12-21 | open | Approved | Approved by Founder 2026-12-21 | not needed: defines a format; the value is re-checked on its product entry |
| ozempic-pen | Product entry for OZEMPIC (semaglutide) injection, solution, single-patient-use pens (all three pen presentations on the label: 2 mg/3 mL, 4 mg/3 mL, 8 mg/3 mL). Not the single-dose prefilled syringes on the same label, and not Ozempic tablets (separate label). Covers the record in storage.json whose product_id is ozempic-pen, once the data pull request adds it. Its storage_* values come from the label's "Prior to first use" paragraph (the unopened pen) and its after_first_use_* values from the "After first use" paragraph (the statement also includes the needle paragraph that follows it, spec Q8), all in Section 16 "Recommended Storage Conditions for OZEMPIC". This row's Status, Verification, effective dates, and re-check date are copied into that record. | Exactly one record in docs/clinical/data/storage.json with product_id ozempic-pen (added by the data pull request; none before it) | FDA label on DailyMed: OZEMPIC- semaglutide injection, solution (Novo Nordisk Pharmaceutical Industries, LP; same label also covers single-dose prefilled syringes). SET ID adec4fd2-6858-4c99-91d4-531f5f2a2d79, SPL version 20, effective 2026-06-01, published on DailyMed 2026-06-10, label highlights "Revised: 5/2026". Section 16, How Supplied/Storage and Handling, "Recommended Storage Conditions for OZEMPIC", single-patient-use pens. https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=adec4fd2-6858-4c99-91d4-531f5f2a2d79 (verbatim quote below the table) | 2026-06-01 | open | Approved | Approved by Founder 2026-12-22 | Every 30 days (this label had three versions in 2026: SPL 18 January, 19 May, 20 June; the brief flags semaglutide labeling changes; Founder decision 2026-12-21, spec Q10). The first date is 30 days after the Founder's Gate 2 approval in the data pull request. Next: 2027-01-21 |
| ozempic-tablet | Product entry for OZEMPIC (semaglutide) tablets, all three strengths on the label (1.5 mg, 4 mg, 9 mg; bottle of 30). Not RYBELSUS (same label; not a search name, spec ozempic-tablet-storage Q1). Covers the record in storage.json whose product_id is ozempic-tablet (added, already Approved, by the data pull request's approval commit; it was never added as Draft). Its storage_* values come from Section 16 "Storage and Handling", both paragraphs, which cover the bottle as supplied. It carries no after_first_use_* keys: Section 16 has no after-first-use paragraph. This row's Status, Verification, effective dates, and re-check date are copied into that record. | Exactly one record in docs/clinical/data/storage.json with product_id ozempic-tablet, as records[2] after eliquis-tablet and ozempic-pen (added by the data pull request's approval commit, PR #11; none before it) | FDA label on DailyMed: OZEMPIC (ORAL SEMAGLUTIDE) TABLET RYBELSUS (ORAL SEMAGLUTIDE) TABLET (Novo Nordisk Pharmaceutical Industries, LP; one label for both brands). SET ID 27f15fac-7d98-4114-a2ec-92494a91da98, SPL version 14 (latest; published on DailyMed 2026-08-19), document and Section 16 effectiveTime 2026-01-30, label "Revised: 1/2026" (confirmed by the Founder on the DailyMed page, at the end of the Highlights of Prescribing Information, 2026-12-22). Section 16, How Supplied/Storage and Handling, "Storage and Handling". https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=27f15fac-7d98-4114-a2ec-92494a91da98 (verbatim quote below the table) | 2026-01-30 | open | Approved | Approved by Founder 2026-12-22 | Every 30 days (this label was re-published three times in 2026: SPL 12 February, 13 May, 14 August; the brief flags semaglutide labeling changes; spec ozempic-tablet-storage D6). The first date is 30 days after the Founder's Gate 2 approval in the data pull request. Next: 2027-01-21 |

## Source notes (for the Founder's verification)

### eliquis-tablet: verbatim label text

Source: DailyMed, SET ID e9481622-7cc6-418a-acb6-c5450daae9b0, SPL version 39
(document header versionNumber 39, effectiveTime 20260817; version history shows
"39, published Nov 12, 2026"; label footer "Revised: 8/2026"). Section 16, HOW
SUPPLIED/STORAGE AND HANDLING, subsection "Storage and Handling":

> Store ELIQUIS and ELIQUIS SPRINKLE at 20°C to 25°C (68°F to 77°F); excursions permitted between 15°C to 30°C (59°F to 86°F) [see USP Controlled Room Temperature].

Founder's review: on 2026-12-20 the Founder checked these storage values
against DailyMed version 39 (Revised 8/2026), Section 16, and approved the spec
(Gate 1) and the Eliquis clinical values (Gate 2): "Wasem Gawish, PharmD,
2026-12-20." Every entry in this table is Approved by Founder 2026-12-20. The
storage.json copy was updated in the same commit.

What the Architect found, for the Founder to confirm against the source:
- This is the only storage paragraph in Section 16. The "How Supplied" table
  (strengths, markings, packages, NDCs) has no storage statement.
- Section 16 says nothing about freezing, light, or moisture. So for
  eliquis-tablet, do_not_freeze, protect_from_light, and protect_from_moisture
  are null.
- The text was read twice, from the DailyMed SPL XML and from the DailyMed
  web page. Both reads gave the same wording. Both came through a web tool
  that summarizes pages, so **please check these characters against the
  label itself**:
  - "between 15°C to 30°C" (the label's wording, not "15°C and 30°C");
  - the degree sign (°, not the look-alike º);
  - the bracketed USP reference, which is probably italic on the label.
- The same label covers four ELIQUIS products: the film-coated tablets, the
  30-day starter pack, tablets for oral suspension, and ELIQUIS SPRINKLE.
  Only the film-coated tablet is in this app's data.
- Out of scope and not used: the Medication Guide and Instructions for Use
  also say "Store ELIQUIS at room temperature between 68°F to 77°F (20°C to
  25°C)." The app uses Section 16 only.
- Values in docs/clinical/data/storage.json for eliquis-tablet, each copied
  from the quote above or from the label title "ELIQUIS (apixaban) tablet,
  film coated":
  - brand_name: ELIQUIS
  - generic_name: apixaban
  - dosage_form: tablet, film coated
  - storage_temperature_range: 20°C to 25°C (68°F to 77°F)
  - storage_excursion: excursions permitted between 15°C to 30°C (59°F to 86°F)
  - do_not_freeze, protect_from_light, protect_from_moisture: null (not stated)

### ozempic-pen: verbatim label text (verified by the Founder at Gate 2, 2026-12-22)

Source: DailyMed, SET ID adec4fd2-6858-4c99-91d4-531f5f2a2d79, SPL version 20
(document header versionNumber 20, effectiveTime 20260601; DailyMed version
history "20, Jun 10, 2026"; the earlier versions were 19 on May 21, 2026, 18 on
Jan 26, 2026, and 17 on Nov 17, 2025). The DailyMed page shows "Updated June 1,
2026" and highlights "Revised: 5/2026". Read by the Architect on 2026-12-21.

Section 16, HOW SUPPLIED/STORAGE AND HANDLING, "Recommended Storage Conditions
for OZEMPIC", under the heading "Single-patient-use pens (with multiple weekly
doses):". The text is three paragraphs, as read:

> Prior to first use, the OZEMPIC pen should be stored in a refrigerator between 2°C to 8°C (36°F to 46°F). Do not store in the freezer or directly adjacent to the refrigerator cooling element. Do not freeze OZEMPIC and do not use OZEMPIC if it has been frozen. OZEMPIC must be kept in the original carton until time of administration.

> After first use of the OZEMPIC pen, the pen can be stored for 56 days at controlled room temperature 15°C to 30°C (59°F to 86°F) or in a refrigerator 2°C to 8°C (36°F to 46°F). Do not freeze. Keep the pen cap on when not in use. OZEMPIC should be protected from excessive heat and sunlight.

> Always remove and safely discard the needle after each injection and store the OZEMPIC pen without an injection needle attached. Always use a new needle for each injection.

A table follows, titled "Single-Patient-Use Pens (with multiple weekly doses)",
as read:
- the column headers are "Prior to first use" and "After first use";
- under Prior to first use: "Refrigerated 2°C to 8°C (36°F to 46°F)", for
  "Until expiration date";
- under After first use: "Room Temperature 15°C to 30°C (59°F to 86°F)" and
  "Refrigerated 2°C to 8°C (36°F to 46°F)", for "56 days".

The table agrees with the paragraphs. The app uses the paragraph text, not the
table.

What the Architect found, for the Founder to confirm against the source:
- **How it was read.** The text came through a web tool that summarizes pages.
  It was read from the DailyMed SPL XML as short consecutive quotes, then
  checked at the joins. **Please check these characters against the label
  itself**:
  - the degree signs;
  - "between 2°C to 8°C" (the label's wording);
  - a single space, with no punctuation or parenthesis, in "controlled room
    temperature 15°C";
  - that the four "Prior to first use" sentences are one paragraph;
  - "Revised: 5/2026".

  The Founder moved this check to the data pull request (spec Q16), where
  the values are verified at Gate 2.
- **Engineer's byte-for-byte check against the official SPL XML (2026-12-21),
  recorded for the Founder's Gate 2 review.** The Engineer (Claude Code) ran
  this check on 2026-12-21. The Founder has not checked these findings yet. It
  is not a verification or an approval: the entry stays Draft / UNVERIFIED
  until the Founder verifies the values at Gate 2 in the data pull request.
  The Engineer downloaded the SPL XML on 2026-12-21 from
  https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/adec4fd2-6858-4c99-91d4-531f5f2a2d79.xml
  and compared the proposed values below with it. It found:
  - SPL versionNumber 20, effectiveTime 20260601. In DailyMed's version
    history, 20 is the latest (published Jun 10, 2026).
  - storage_statement, storage_temperature_range, and do_not_freeze each
    appear exactly in the label text.
  - after_first_use_statement equals the label's "After first use of the
    OZEMPIC pen…" paragraph, then one space, then the "Always remove and
    safely discard the needle…" paragraph. Both paragraphs are exact. The
    needle paragraph occurs once in the label.
  - after_first_use_temperature_range and after_first_use_duration ("56
    days") are inside after_first_use_statement.
  - The only non-ASCII character in the values is U+00B0 DEGREE SIGN (so the
    degree signs are correct and there are no non-breaking spaces).
  - "Revised: 5/2026" does **not** appear literally in the XML. The newest
    section effectiveTimes, including Section 16 HOW SUPPLIED/STORAGE AND
    HANDLING, are 20260519. That is likely what the DailyMed page renders as
    "Revised: 5/2026". Elsewhere in the XML, the Instructions for Use say
    "Revised: June/2026" and the Medication Guide says "Revised: 01/2025".
  - Q16, the wording of label_version (left open by this check): closed by
    the Founder at Gate 2 on 2026-12-22. See the Founder's review below.
- **Founder's review (Gate 2, 2026-12-22).** The Founder verified the
  ozempic-pen values against the source and approved the entry, in these
  words: "Gate 2 approval, Wasem Gawish, PharmD, 2026-12-22: I verified the
  ozempic-pen record against DailyMed OZEMPIC label SET ID
  adec4fd2-6858-4c99-91d4-531f5f2a2d79, SPL version 20 (effective
  2026-06-01), "Revised: 5/2026", Section 16: storage_statement,
  storage_temperature_range, do_not_freeze, the three after-first-use values,
  brand, generic, dosage form, label_url, and the null fields. All match."
  - Q16 decision: "keep label_version as "DailyMed SPL version 20 (effective
    2026-06-01); label Revised: 5/2026"."
  - Entry decision: "Approved by Founder 2026-12-22, re-check every 30 days,
    next 2027-01-21."
  - The ozempic-pen row in the table is Approved by Founder 2026-12-22. The
    record was added to storage.json, already Approved with recheck_date
    2027-01-21, in the same commit (the data pull request, PR #7).
- **Proposed values for the ozempic-pen record**, each an exact copy or
  excerpt of the quotes above (spec docs/specs/ozempic-pen-storage.md):
  - brand_name: OZEMPIC
  - generic_name: semaglutide
  - dosage_form: injection, solution (label title)
  - storage_statement: the first paragraph
  - storage_temperature_range: 2°C to 8°C (36°F to 46°F)
  - storage_excursion: null (not stated in the first paragraph)
  - do_not_freeze: Do not store in the freezer or directly adjacent to the
    refrigerator cooling element. Do not freeze OZEMPIC and do not use OZEMPIC if
    it has been frozen. (Founder decision Q9, 2026-12-21: both sentences, one
    contiguous excerpt of the first paragraph)
  - protect_from_light: null. "Must be kept in the original carton" is shown in
    the statement but is not interpreted as a light instruction, because the
    label gives no reason for it.
  - protect_from_moisture: null
  - after_first_use_statement: the second paragraph followed by the third
    (needle) paragraph, joined with a single space, both word for word (Founder
    decision Q8, 2026-12-21). It is the label's two paragraphs exactly, with the
    paragraph break replaced by one space:
    "After first use of the OZEMPIC pen, the pen can be stored for 56 days at
    controlled room temperature 15°C to 30°C (59°F to 86°F) or in a refrigerator
    2°C to 8°C (36°F to 46°F). Do not freeze. Keep the pen cap on when not in
    use. OZEMPIC should be protected from excessive heat and sunlight. Always
    remove and safely discard the needle after each injection and store the
    OZEMPIC pen without an injection needle attached. Always use a new needle
    for each injection." (Wrapped here for reading. In the proposed record
    it is one line, with single spaces.)
  - after_first_use_temperature_range: controlled room temperature 15°C to 30°C
    (59°F to 86°F) or in a refrigerator 2°C to 8°C (36°F to 46°F). An excerpt of
    the second paragraph, so still inside the joined statement.
  - after_first_use_duration: 56 days. Also still inside the joined statement.
- **The single-dose prefilled syringes on the same label have different
  storage**, so they are not in the data (spec Q6). As read:
  - "Store the OZEMPIC prefilled syringe refrigerated at 2°C to 8°C (36°F to
    46°F)."
  - "If needed, the syringe can be kept from 8°C to 30°C (46°F to 86°F) up to
    28 days."
  - "Do not freeze OZEMPIC and do not use OZEMPIC if it has been frozen."
  - "Protect OZEMPIC from light."
  - "OZEMPIC must be kept in the original carton until time of administration."
  - "Discard the OZEMPIC syringe after use."
- **Pen presentations** (How Supplied table, as read; strengths and NDCs are not
  used by the app):
  - 2 mg/3 mL, for 0.25 mg or 0.5 mg doses, NDC 0169-4181-13;
  - 4 mg/3 mL, for 1 mg doses, NDC 0169-4130-13;
  - 8 mg/3 mL, for 2 mg doses, NDC 0169-4772-12.
- **Ozempic tablets** are on a separate DailyMed label, shared with RYBELSUS:
  SET ID 27f15fac-7d98-4114-a2ec-92494a91da98, found by search and not opened.
  Not used. (Now its own product entry, ozempic-tablet; see below.)
- **Out of scope and not used:** the Medication Guide and the Instructions for
  Use storage wording.

### ozempic-tablet: verbatim label text (verified by the Founder at Gate 2, 2026-12-22)

Source: DailyMed, SET ID 27f15fac-7d98-4114-a2ec-92494a91da98, title
"OZEMPIC (ORAL SEMAGLUTIDE) TABLET RYBELSUS (ORAL SEMAGLUTIDE) TABLET [NOVO
NORDISK PHARMACEUTICAL INDUSTRIES, LP]". SPL document versionNumber 14,
effectiveTime 20260130; Section 16 effectiveTime 20260130. DailyMed version
history: 14 published Aug 19, 2026 (latest); 13 published May 20 and May 18,
2026; 12 published Feb 23, 2026.

Who read it, and how (provenance):
- The Engineer (Claude Code) downloaded the SPL XML and history.json on
  2026-12-22 from
  https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/27f15fac-7d98-4114-a2ec-92494a91da98.xml
  and reported the title, versions, How Supplied, and the two storage
  paragraphs (whitespace collapsed).
- The Architect read the same XML on 2026-12-22 through a web tool that
  summarizes pages, in parts. It gave the same storage text, split into
  text runs as quoted below.
- **Engineer's re-download and byte-for-byte check (2026-12-22), recorded
  for the Founder's Gate 2 review.** The Engineer (Claude Code) downloaded
  history.json and the SPL XML again on 2026-12-22 from
  https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/27f15fac-7d98-4114-a2ec-92494a91da98/history.json
  and the matching .xml. This check was not itself a verification or an
  approval; the Founder's Gate 2 verification is recorded below. The
  Engineer found:
  - SPL version 14 (published Aug 19, 2026) is still the latest; document
    effectiveTime 20260130.
  - Checked against Section 16 (LOINC code 34069-5), with whitespace in
    text runs collapsed to single spaces: storage_statement equals
    paragraph 1, then one space, then paragraph 2, exactly.
  - storage_temperature_range, storage_excursion, and protect_from_moisture
    each occur exactly once inside storage_statement.
  - The only non-ASCII character in the values is U+00B0 DEGREE SIGN; there
    are no non-breaking spaces.
  - Section 16 says nothing about freezing or light, so do_not_freeze and
    protect_from_light are null.
  - "Revised: 1/2026" is the only "Revised" string in the XML.
  - "oral semaglutide" appears in the SPL (product data). It is not a
    search name (spec Q2).
  - A simulation of the approval commit (Gate 2 date 2026-12-22, re-check
    2027-01-21) in a scratch copy passed the validator (also with
    --expiring-within 14) and all 446 tests. Reverting OZ-003 or GS-013 to
    "ozempic-pen" made the golden tests fail, so those rows are exercised.
    The OT rows are not exercised by any test until the tablet acceptance
    tests (spec delivery step 4).
- **Founder's review (Gate 2, 2026-12-22).** The Founder verified the
  ozempic-tablet values against the source and approved the entry, in
  these words: "Gate 2 approval, Wasem Gawish, PharmD, 2026-12-22: I
  verified the ozempic-tablet record against the DailyMed OZEMPIC /
  RYBELSUS tablets label, SET ID 27f15fac-7d98-4114-a2ec-92494a91da98, SPL
  version 14 (effective 2026-01-30), Section 16 Storage and Handling:
  storage_statement, storage_temperature_range, storage_excursion,
  protect_from_moisture, brand, generic, dosage form "tablet", label_url,
  and the null do_not_freeze and protect_from_light. All match."
  - label_version decision: "label_version stays "DailyMed SPL version 14
    (effective 2026-01-30); label Revised: 1/2026"."
  - Correction for the record, in the Founder's words: "I confirmed
    "Revised: 1/2026" at the end of the Highlights of Prescribing
    Information on the DailyMed page, not only in the Medication Guide."
  - Entry decision: "Approved by Founder 2026-12-22, re-check every 30
    days, next 2027-01-21."
  - The ozempic-tablet row in the table is Approved by Founder 2026-12-22.
    The record was added to storage.json as records[2], already Approved
    with recheck_date 2027-01-21, in the same commit (the data pull
    request, PR #11).

Section 16, HOW SUPPLIED/STORAGE AND HANDLING, "Storage and Handling". Two
paragraphs, as read (the first is split into three text runs in the XML,
joined here with single spaces):

> Store RYBELSUS and OZEMPIC tablets at 20°C to 25°C (68°F to 77°F); excursions permitted to 15°C to 30°C (59°F to 86°F) [see USP Controlled Room Temperature]. Store and dispense in the original bottle.

> Store tablets in the original bottle until use to protect tablets from moisture. Store product in a dry place away from moisture.

What the Architect found, for the Founder to confirm against the source
(confirmed at Gate 2, 2026-12-22; see the Founder's review above):
- **No after-first-use paragraph.** Section 16 says nothing about storage
  after the bottle is opened. So the record carries no after_first_use_*
  keys.
- **How the label names the drug** (spec Q2):
  - Highlights: "OZEMPIC (semaglutide) tablets, for oral use" and "RYBELSUS
    (semaglutide) tablets, for oral use";
  - OZEMPIC carton text (1.5 mg, 4 mg, 9 mg): "(semaglutide) Tablets";
  - Medication Guide: "Active Ingredient in RYBELSUS and OZEMPIC:
    semaglutide";
  - SPL product data: product name "OZEMPIC", generic medicine name "oral
    semaglutide", ingredient substance "SEMAGLUTIDE", form "TABLET". The
    DailyMed page title uses "oral semaglutide".
- **"Revised" date:** the Medication Guide says "Revised: 1/2026". The
  Highlights "Revised:" line was not found in the parts of the XML the
  Architect read, and the Architect guessed DailyMed renders it from the
  effective date 2026-01-30, as for the pen. Resolved at Gate 2: the
  Founder confirmed "Revised: 1/2026" at the end of the Highlights of
  Prescribing Information on the DailyMed page, 2026-12-22.
- **Characters checked against the label itself** (resolved: the Founder
  verified storage_statement, storage_excursion and the other values at
  Gate 2, 2026-12-22; "All match"):
  - the degree signs;
  - "excursions permitted to 15°C to 30°C" ("to", where the Eliquis label
    says "between");
  - one space before "[see USP Controlled Room Temperature]." (a text-run
    join in the XML);
  - that the two paragraphs are joined with one space in storage_statement.
- **Proposed values for the ozempic-tablet record** (spec
  docs/specs/ozempic-tablet-storage.md), each an exact copy or excerpt of
  the quotes above:
  - brand_name: OZEMPIC
  - generic_name: semaglutide (spec Q2)
  - dosage_form: tablet (DailyMed title; SPL form code TABLET)
  - storage_statement: the first paragraph, one space, the second paragraph
  - storage_temperature_range: 20°C to 25°C (68°F to 77°F)
  - storage_excursion: excursions permitted to 15°C to 30°C (59°F to 86°F)
  - do_not_freeze: null (not stated)
  - protect_from_light: null (not stated). "Store and dispense in the
    original bottle" is shown in the statement and is not interpreted as a
    light or moisture instruction.
  - protect_from_moisture: Store tablets in the original bottle until use to
    protect tablets from moisture. Store product in a dry place away from
    moisture. (the whole second paragraph, one contiguous excerpt)
  - label_version: DailyMed SPL version 14 (effective 2026-01-30); label
    Revised: 1/2026
- **How Supplied, as read** (not used by the app):
  - OZEMPIC tablets: 1.5 mg, 4 mg, 9 mg; white to light yellow, round,
    debossed "1.5" / "4" / "9" on one side and "novo" on the other; bottle
    of 30; NDCs 0169-1715-30, 0169-1704-30, 0169-1709-30.
  - RYBELSUS: 3 mg, 7 mg, 14 mg (oval); bottle of 30; NDCs 0169-4303-30,
    0169-4307-30, 0169-4314-30.
- **Out of scope and not used:** the Medication Guide storage wording:
  "Store RYBELSUS or OZEMPIC tablets at room temperature between 68°F and
  77°F (20°C to 25°C)." "Store in a dry place away from moisture." "Store
  tablets in the original closed RYBELSUS or OZEMPIC bottle until you are
  ready to take one." "Do not store in any other container." The app uses
  Section 16 only.

### Why product entries and field entries are separate

The validator requires every key in a data file to be a Field / rule name in
this table. Freshness (effective dates, re-check) has to be tracked per product,
because each product cites its own label. So the table has two kinds of row:
- **Field entries** (product_id through recheck_date): what each key means and
  its format. They hold no clinical value and need no re-check.
- **Product entries** (eliquis-tablet): one per product. They carry the label
  citation, the effective dates, and the re-check date. The weekly check reads
  them.

### Approval copy in the data file (Founder decision 2026-12-20; ADR-0002)

The app does not take approval status or dates from this dictionary. They are
copied into docs/clinical/data/storage.json:
- Each record copies its product entry's Status, Verification, Effective from,
  Effective until, and next re-check date into entry_status,
  entry_verification, effective_from, effective_until, and recheck_date.
- The top-level "field_entries" object copies the Status and Verification of
  each field entry. It is not a record, so the validator does not check its
  keys.

The app never opens this dictionary (Founder decision 2026-12-20). It serves a
record only when its copied product-entry approval, and the copied approval of
every field entry, say Approved by Founder.

Comparing the copy with this dictionary is the job of the automatic checks,
not the app. The clinical data validator has done this since the Founder's
rules pull request #3 (2026-12-21). See ADR-0002.

Any change to an entry's Status, Verification, or dates must change this table
and storage.json in the same commit.

Exception, for the optional after-first-use fields (ADR-0003):
- storage.json holds a field_entries copy for after_first_use_statement,
  after_first_use_temperature_range, and after_first_use_duration only once a
  record uses them.
- Their rows were Approved on 2026-12-21, when no record used them, so
  storage.json had no copies then. The validator requires copies only for keys
  that appear in records or field_entries.
- The copies were added, equal to these rows, in the same commit as the
  ozempic-pen record (the Gate 2 approval commit of the data pull request,
  PR #7, 2026-12-22).
