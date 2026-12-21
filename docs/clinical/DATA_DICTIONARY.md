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
not the app. Until the Founder extends the clinical data validator to do it, a
unit test in the code pull request does the comparison. See ADR-0002 for the
gap that remains until then.

Any change to an entry's Status, Verification, or dates must change this table
and storage.json in the same commit.
