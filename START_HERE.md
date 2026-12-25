# Al Kabir Al Kabir - complete app

This build starts from the first the original source ZIP. The animations, logo, doctor presets and reporting interface are applied to that original source. Every original file outside `app/templates/` and `app/static/` is unchanged.

## Open the app

For a fresh installation, follow the original `README.md` to set up Flask and MySQL, apply the original migration and seed the demonstration accounts.

For an existing working installation, stop Flask and copy the complete `app/templates/` and `app/static/` folders from this archive into the same locations in your project. Include every file and the nested fonts/vendor folders. Restart Flask and press Ctrl + F5 in your browser. Your current database and .env continue to be used; this frontend update requires no migration or reseeding.

Launch through the Flask server, not by opening an HTML template as a file.

## The requested workflow

**Lab / US -> patient details -> test / scan -> results -> Save & Print**

Use the **admin** account for the complete combined workflow. Its existing Administrator role can register patients, create visits/orders, enter results and release reports. Other accounts retain their original permissions.

1. Click **Lab - new report** or **US - new report** in the navigation, or use the two report cards on Overview.
2. Enter a new patient's name and optional date of birth, sex, phone and address, or choose an existing patient. Select the referring doctor on this same page.
3. Select the test or scan. For a configured service, the catalog fee is shown; enter the actual fee for a new service.
4. Enter results in the popup. Numeric fields include units. Text/qualitative fields accept typed results. Ultrasound reports ask for findings, measurements with units, and the clinician's impression.
5. Click **Save & Print**. The interface creates or reuses the patient/visit as selected, saves a new order and report, records the results, and uses the original verification/release actions automatically under the signed-in account's permissions.
6. The saved report opens in the print view and its PDF is prepared for download. Use **Download PDF** to download again, or **Print / save PDF** to open the browser print dialog. Browsers that block automatic downloads may require a click on Download PDF.
7. Click **New test** or **New scan** to start the next report. The patient, doctor and active visit can carry over; the next test order and report are new records with new report numbers and PDF filenames.

Every new test order gets its own report. A repeated test for the same patient also creates a separate report, preserving the earlier result. A multi-parameter test creates one report containing all of that test's entered parameters.

The optional **Save draft** action keeps a report editable. A draft cannot be printed through the protected print route until an authorized verifier releases it. Save & Print performs that release for an authorized account after saving the entered values.

## Any test or examination

Choose a service already in the catalog, use a quick blood sugar/HbA1c preset, or select **Add any new test / scan**.

For a new laboratory test, enter its name and define its result field(s): parameter name, Number or Text, and unit for numeric results. Add as many parameters as the test needs. The definition is saved to the existing catalog when the report is saved and is available for later reports. This uses the existing administrative permissions.

For a new ultrasound examination, enter its name and optional body region, then enter the findings, measurements and impression.

The frontend does not infer a new test's parameters, units, reference ranges, diagnosis or interpretation from its name. Quick blood glucose presets use mg/dL and HbA1c uses %. Other configured tests retain their configured units; custom units and reference ranges are entered by staff. Changing a unit does not convert a numeric value.

The original seed catalog contains illustrative placeholder parameters and demonstration units. It is retained unchanged. The quick presets create usable single-parameter glucose/HbA1c definitions; a custom test lets you define any other required result fields explicitly.

## Your doctors and logo

The uploaded logo appears in navigation, sign-in, the overview, report screens and PDFs.

Click **Add your care team** on the reporting form, or **Your care team** in Doctors/Appointments. Add the supplied doctors once, with the clinic's actual consultation fees:

- Dr Muhammad Masab - MBBS
- Dr Sakib Afridi - MBBS
- Dr Nazish - Gynecologist + Ultrasound

These controls create real doctor records through the existing doctor form. Existing active matching names are reused. No registration numbers or unprovided qualifications are invented.

A new diagnostics-only visit defaults to a consultation fee of 0. The selected test/scan fee is separate. Expand **Visit & consultation fee** to reuse an active visit for the selected patient/doctor or to enter a consultation fee when appropriate. The original backend's billing rules still apply.

## Printed reports

PDFs are generated from each saved report's actual patient, investigation and entered results. They include the supplied logo, patient name and MRN, sex/date of birth, referring doctor, test or examination, order/report numbers, version, dates, preparer/verifier and this address in the header/footer:

**AL KABIR HEALTHCARE CENTER**

Long PDF exports repeat the clinic header/footer and page numbers. All exporter scripts and fonts are bundled locally. The PDF can be regenerated from Saved reports later. Downloaded PDFs are not automatically uploaded as report attachments; the original protected attachment option remains available.

## Data and retries

Patient information, visits, orders, report statuses and results are saved to the existing database tables, using the original server routes and CSRF protection. Browser storage holds only interface preferences, not clinical entries.

The interface coordinates several existing server transactions. If a later save fails, earlier confirmed records remain saved. It retains pending results while the page remains open and reloads saved results before retrying. If a new patient/visit/order save cannot be confirmed because the connection fails, it stops automatic retry and points to the record directory to check before creating another record.

Released reports are protected by the original backend. Corrections use its existing amendment workflow. A new test should be created with New test/New scan, rather than editing a previous released report.

## Verification

See `docs/UI_VERIFICATION.md` for completed checks and `docs/ORIGINAL_FILE_HASHES.json` for the unchanged original-file hashes.

The original README, SQL, schema, migrations, test suite and full backend source are included.
