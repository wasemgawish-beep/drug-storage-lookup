# Clinical Data Dictionary: CORE Storage Lookup

Every clinical field and rule the app uses. Nothing clinical may be used in the
app unless it appears here as Approved. The Architect finds and cites the source
for every entry; the Owner opens the source and verifies it before approving.

| Field / rule | Plain-language meaning | Allowed values or format | Source (link + version) | Effective from | Effective until | Status | Verification | Re-check |
|---|---|---|---|---|---|---|---|---|
| eliquis-tablet | Product entry for ELIQUIS (apixaban) tablet, film coated. Covers the record in storage.json whose product_id is eliquis-tablet. Its storage values are copied from the label's Section 16 Storage and Handling statement, which covers the unopened product. The app reads this row's Status, Verification, effective dates, and re-check date to decide whether the record may be shown and whether to warn. | Exactly one record in docs/clinical/data/storage.json with product_id eliquis-tablet | FDA label on DailyMed: ELIQUIS (apixaban) tablet, film coated (same label also covers the starter pack, tablets for oral suspension, and ELIQUIS SPRINKLE). SET ID e9481622-7cc6-418a-acb6-c5450daae9b0, SPL version 39, effective 2026-08-17, published on DailyMed 2026-11-12, label "Revised: 8/2026". Section 16, Storage and Handling. https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=e9481622-7cc6-418a-acb6-c5450daae9b0 (verbatim quote below the table) | 2026-08-17 | open | Draft | UNVERIFIED | Every 90 days (labels can change without notice; quarterly is proportionate for a stable room-temperature product in a short trial). Next: 2027-03-20 |
| product_id | Stable key for one product record. Links the record to its product entry in this dictionary. Not a clinical value and never shown as one. | Lowercase letters, digits, and hyphens; unique across storage.json; must equal the Field / rule name of an Approved product entry in this table | Field definition: docs/specs/eliquis-storage-lookup.md (no clinical value; values cite their product entry) | 2026-12-20 | open | Draft | UNVERIFIED | not needed: defines a format, not a fact about a product; product facts are re-checked on the product entry |
| brand_name | Brand name of the product, as printed on its FDA label. One of the two names a search can match. | Non-empty text, copied as printed on the label, no leading or trailing spaces | Field definition: docs/specs/eliquis-storage-lookup.md. Each value cites its product entry (for eliquis-tablet: the label title "ELIQUIS (apixaban) tablet, film coated") | 2026-12-20 | open | Draft | UNVERIFIED | not needed: defines a format; the value is re-checked on its product entry |
| generic_name | Established (generic) name of the active ingredient, as printed on the label. The other name a search can match. | Non-empty text, copied as printed on the label, no leading or trailing spaces | Field definition: docs/specs/eliquis-storage-lookup.md. Each value cites its product entry (for eliquis-tablet: "apixaban" in the label title) | 2026-12-20 | open | Draft | UNVERIFIED | not needed: defines a format; the value is re-checked on its product entry |
| dosage_form | Dosage form of the product, as listed on the label. Shown with every result so a name that matches several products never shows one product's storage under another's name. | Non-empty text, copied from the label's product listing | Field definition: docs/specs/eliquis-storage-lookup.md. Each value cites its product entry (for eliquis-tablet: "tablet, film coated" in the label title) | 2026-12-20 | open | Draft | UNVERIFIED | not needed: defines a format; the value is re-checked on its product entry |
| storage_statement | The complete storage statement for the unopened product, copied character for character from Section 16 of the label. Always shown, so the user can read the label's own words. | Non-empty text, copied exactly from the label; never paraphrased, shortened, or corrected | Field definition: docs/specs/eliquis-storage-lookup.md. Each value cites its product entry | 2026-12-20 | open | Draft | UNVERIFIED | not needed: defines a format; the value is re-checked on its product entry |
| storage_temperature_range | The storage temperature range for the unopened product, as worded in the storage statement. | Non-empty text that appears exactly, character for character, inside storage_statement. No numbers are parsed or converted. | Field definition: docs/specs/eliquis-storage-lookup.md. Each value cites its product entry | 2026-12-20 | open | Draft | UNVERIFIED | not needed: defines a format; the value is re-checked on its product entry |
| storage_excursion | Temperature excursions the label permits, when stated in the same storage statement. | Text that appears exactly inside storage_statement, or null when the statement permits no excursion. Null means the statement is silent; it never means "any temperature is fine." | Field definition: docs/specs/eliquis-storage-lookup.md. Each value cites its product entry | 2026-12-20 | open | Draft | UNVERIFIED | not needed: defines a format; the value is re-checked on its product entry |
| do_not_freeze | The label's do-not-freeze instruction for the unopened product, when the label gives one. | Text that appears exactly inside storage_statement, or null when the statement has no such instruction. Null never means "freezing is allowed." | Field definition: docs/specs/eliquis-storage-lookup.md. Each value cites its product entry | 2026-12-20 | open | Draft | UNVERIFIED | not needed: defines a format; the value is re-checked on its product entry |
| protect_from_light | The label's protect-from-light instruction for the unopened product, when the label gives one. | Text that appears exactly inside storage_statement, or null when the statement has no such instruction | Field definition: docs/specs/eliquis-storage-lookup.md. Each value cites its product entry | 2026-12-20 | open | Draft | UNVERIFIED | not needed: defines a format; the value is re-checked on its product entry |
| protect_from_moisture | The label's protect-from-moisture instruction for the unopened product, when the label gives one. | Text that appears exactly inside storage_statement, or null when the statement has no such instruction | Field definition: docs/specs/eliquis-storage-lookup.md. Each value cites its product entry | 2026-12-20 | open | Draft | UNVERIFIED | not needed: defines a format; the value is re-checked on its product entry |
| label_url | Link to the FDA label the product's storage values come from. Shown under every answer. | An https:// link to the label (DailyMed set-level page preferred) | Field definition: docs/specs/eliquis-storage-lookup.md. Each value must match the link in its product entry's Source | 2026-12-20 | open | Draft | UNVERIFIED | not needed: defines a format; the link is re-checked on its product entry |
| label_version | Version of the label the values were copied from. Shown under every answer. | Non-empty text naming the SPL version, its effective date, and the label's "Revised" date | Field definition: docs/specs/eliquis-storage-lookup.md. Each value must match the version in its product entry's Source | 2026-12-20 | open | Draft | UNVERIFIED | not needed: defines a format; the version is re-checked on its product entry |

## Source notes (for the Founder's verification)

### eliquis-tablet: verbatim label text

Source: DailyMed, SET ID e9481622-7cc6-418a-acb6-c5450daae9b0, SPL version 39
(document header versionNumber 39, effectiveTime 20260817; version history shows
"39, published Nov 12, 2026"; label footer "Revised: 8/2026"). Section 16, HOW
SUPPLIED/STORAGE AND HANDLING, subsection "Storage and Handling":

> Store ELIQUIS and ELIQUIS SPRINKLE at 20°C to 25°C (68°F to 77°F); excursions permitted between 15°C to 30°C (59°F to 86°F) [see USP Controlled Room Temperature].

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
- **Field entries** (product_id through label_version): what each key means and
  its format. They hold no clinical value and need no re-check.
- **Product entries** (eliquis-tablet): one per product. They carry the label
  citation, the effective dates, and the re-check date. The weekly check reads
  them.

The app serves a record only when its product entry, and the field entry for
every key the record uses, are all Approved.
