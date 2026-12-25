# UI verification

## Original source preserved

Built from the original uploaded 41-file source archive. All 29 original files outside templates/static were checked byte-for-byte with SHA-256 and remain unchanged. This includes the Flask app, routes, models, services, validation, permissions, integrity guards, seed, configuration, requirements, migrations, original documents and tests.

## Existing tests

`python3 -m pytest -q`: **18 passed, 2 skipped**. The skipped checks require a dedicated MySQL integration database. The local verification used disposable synthetic SQLite databases and does not establish MySQL concurrency behavior.

## Combined-flow integration checks

The actual frontend scripts were run in a DOM test environment against the real, unchanged Flask routes with CSRF enabled. Confirmed:

- A new patient is registered within the reporting flow.
- A blood sugar result of 300 mg/dL saves, verifies, releases and navigates to a new print view through Save & Print.
- Repeating the same test for the same patient with 150 creates a different order and report number. The two generated PDFs contain different saved values and filenames.
- New test reuses the selected patient, doctor and active visit when carried over from the prior print view.
- A custom panel supports multiple numeric/text parameters, saves the new catalog definition and generates a report containing those entries.
- A simulated transport failure after a result was committed can be retried without creating duplicate result rows, reports or parameter definitions.
- A custom ultrasound examination saves findings, units in measurements and the impression, then releases its own report.
- Required fields block saving before database writes.
- Optional drafts remain protected from printing until released.
- No uncaught application-script errors occurred in the integration flows.

## Managed browser checks

Using the supported managed preview browser and a disposable synthetic fixture session:

- Entered a new patient in the combined lab form.
- Added all three supplied doctor names using the care-team controls and selected the actual saved doctor records.
- Entered 300 mg/dL and used Save & Print to reach a released, branded report.
- Repeated blood sugar with 150 for that patient and reached a different released report, showing the second value. The print view confirmed PDF creation automatically.
- Entered ultrasound findings, a measurement and an impression with Dr Nazish selected, then reached the released ultrasound print view.

The browser's download-event observer timed out during one automatic Blob download observation. PDF creation was confirmed by the print-view status, and the exporter itself was additionally verified by generating and inspecting the PDF bytes. Automatic file saving may depend on the browser's download settings; the explicit download and native print actions remain available.

## PDF checks

Executed the actual bundled PDF exporter against saved report HTML for two separate blood sugar orders, a custom numeric/text panel and a custom ultrasound examination. Text extraction verified distinct report IDs and the exact entered values; a five-page stress case retained its final text marker. Rendered lab, ultrasound and continuation pages were inspected for readable headers, tables, units, spacing and footers.

Generated PDF test files and test patient databases are internal verification material and are excluded from the delivered archive. The production package contains no preview fixture, automatic test sign-in, preview dependency tree or test-only backend route.
