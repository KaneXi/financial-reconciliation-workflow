import fs from "node:fs/promises";
import path from "node:path";
import process from "node:process";
import ExcelJS from "exceljs";

const args = process.argv.slice(2);
const valueAfter = (flag) => {
  const index = args.indexOf(flag);
  return index >= 0 ? args[index + 1] : null;
};

const projectRoot = path.resolve(valueAfter("--root") ?? process.cwd());
const workflow = valueAfter("--workflow");

if (!new Set(["transaction-pattern-analysis", "bank-tax-evidence-reconciliation"]).has(workflow)) {
  throw new Error("A supported --workflow value is required.");
}

const palette = {
  navy: "FF172033",
  teal: "FF0F766E",
  paleTeal: "FFE9F5F3",
  paleBlue: "FFEEF3F8",
  line: "FFD8DEE8",
  white: "FFFFFFFF",
  ink: "FF172033",
};

const solidFill = (argb) => ({ type: "pattern", pattern: "solid", fgColor: { argb } });
const thinBorder = {
  top: { style: "thin", color: { argb: palette.line } },
  left: { style: "thin", color: { argb: palette.line } },
  bottom: { style: "thin", color: { argb: palette.line } },
  right: { style: "thin", color: { argb: palette.line } },
};
const displayName = (name) => name.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());

const createWorkbook = () => {
  const workbook = new ExcelJS.Workbook();
  workbook.creator = " ";
  workbook.lastModifiedBy = " ";
  workbook.created = new Date("2032-01-01T00:00:00Z");
  workbook.modified = new Date("2032-01-01T00:00:00Z");
  workbook.calcProperties.fullCalcOnLoad = true;
  return workbook;
};

const addBaseSheet = (workbook, name, title, subtitle) => {
  const sheet = workbook.addWorksheet(name, { views: [{ showGridLines: false }] });
  sheet.mergeCells("A1:H1");
  for (let column = 1; column <= 8; column += 1) {
    const cell = sheet.getCell(1, column);
    cell.fill = solidFill(palette.navy);
    cell.font = { bold: true, color: { argb: palette.white }, size: 18 };
    cell.alignment = { vertical: "middle" };
  }
  const titleCell = sheet.getCell("A1");
  titleCell.value = title;
  sheet.getRow(1).height = 30;

  sheet.mergeCells("A2:H2");
  for (let column = 1; column <= 8; column += 1) {
    const cell = sheet.getCell(2, column);
    cell.fill = solidFill(palette.paleTeal);
    cell.font = { color: { argb: palette.ink }, italic: true };
    cell.alignment = { wrapText: true, vertical: "middle" };
  }
  const subtitleCell = sheet.getCell("A2");
  subtitleCell.value = subtitle;
  sheet.getRow(2).height = 34;
  for (let index = 1; index <= 8; index += 1) sheet.getColumn(index).width = 16;
  return sheet;
};

const normalizeValue = (column, value) => {
  if (value === null || value === undefined) return "";
  if (column.includes("count") || column.includes("amount") || column.includes("difference")) {
    return Number(value);
  }
  return value;
};

const writeTable = (sheet, startRow, columns, rows, tableName) => {
  const tableRows = rows.map((row) => columns.map((column) => normalizeValue(column, row[column])));
  sheet.addTable({
    name: tableName,
    ref: `A${startRow}`,
    headerRow: true,
    style: { theme: "TableStyleMedium2", showRowStripes: true },
    columns: columns.map((column) => ({ name: displayName(column) })),
    rows: tableRows,
  });

  const endRow = startRow + Math.max(rows.length, 1);
  const header = sheet.getRow(startRow);
  header.height = 28;
  for (let index = 1; index <= columns.length; index += 1) {
    const cell = header.getCell(index);
    cell.fill = solidFill(palette.teal);
    cell.font = { bold: true, color: { argb: palette.white } };
    cell.alignment = { wrapText: true, vertical: "middle" };
    cell.border = thinBorder;
  }

  if (!rows.length) sheet.getCell(startRow + 1, 1).value = "No records";
  for (let rowIndex = startRow + 1; rowIndex <= endRow; rowIndex += 1) {
    const row = sheet.getRow(rowIndex);
    row.alignment = { wrapText: true, vertical: "top" };
    for (let columnIndex = 1; columnIndex <= columns.length; columnIndex += 1) {
      const cell = row.getCell(columnIndex);
      cell.border = thinBorder;
      const columnName = columns[columnIndex - 1];
      if (columnName.includes("amount") || columnName.includes("difference")) {
        cell.numFmt = "#,##0.00;[Red](#,##0.00);-";
      } else if (columnName.includes("count")) {
        cell.numFmt = "#,##0";
      }
    }
  }

  columns.forEach((columnName, index) => {
    const column = sheet.getColumn(index + 1);
    if (columnName.includes("reason") || columnName.includes("note")) column.width = 36;
    else if (columnName.includes("status") || columnName.includes("label")) column.width = 25;
    else if (columnName.includes("id") || columnName.includes("key")) column.width = 20;
    else column.width = 16;
  });
  sheet.views = [{ state: "frozen", ySplit: startRow, showGridLines: false }];
  return { endRow };
};

const writeNarrative = (sheet, startRow, paragraphs) => {
  let row = startRow;
  for (const [heading, text] of paragraphs) {
    sheet.mergeCells(`A${row}:H${row}`);
    for (let column = 1; column <= 8; column += 1) {
      const cell = sheet.getCell(row, column);
      cell.fill = solidFill(palette.teal);
      cell.font = { bold: true, color: { argb: palette.white } };
    }
    const headingCell = sheet.getCell(`A${row}`);
    headingCell.value = heading;
    row += 1;
    sheet.mergeCells(`A${row}:H${row + 1}`);
    for (let narrativeRow = row; narrativeRow <= row + 1; narrativeRow += 1) {
      for (let column = 1; column <= 8; column += 1) {
        const cell = sheet.getCell(narrativeRow, column);
        cell.fill = solidFill(palette.paleBlue);
        cell.font = { color: { argb: palette.ink } };
        cell.alignment = { wrapText: true, vertical: "top" };
      }
    }
    const textCell = sheet.getCell(`A${row}`);
    textCell.value = text;
    sheet.getRow(row).height = 28;
    sheet.getRow(row + 1).height = 28;
    row += 3;
  }
};

const styleMetricBlock = (sheet) => {
  for (let column = 1; column <= 8; column += 1) {
    const cell = sheet.getCell(4, column);
    cell.fill = solidFill(palette.paleBlue);
    cell.font = { bold: true, color: { argb: palette.ink } };
  }
  for (let column = 1; column <= 8; column += 1) {
    const cell = sheet.getCell(5, column);
    cell.font = { bold: true, color: { argb: palette.teal }, size: 18 };
    cell.numFmt = "#,##0";
  }
};

const writeMetricHeaders = (sheet, labels) => {
  [1, 3, 5, 7].forEach((column, index) => {
    sheet.getCell(4, column).value = labels[index];
  });
};

const addAuthorityNote = (summary, heading, text) => {
  summary.mergeCells("A7:H7");
  for (let column = 1; column <= 8; column += 1) {
    summary.getCell(7, column).fill = solidFill(palette.teal);
    summary.getCell(7, column).font = { bold: true, color: { argb: palette.white } };
  }
  summary.getCell("A7").value = heading;
  summary.mergeCells("A8:H10");
  for (let row = 8; row <= 10; row += 1) {
    for (let column = 1; column <= 8; column += 1) {
      summary.getCell(row, column).fill = solidFill(palette.paleTeal);
      summary.getCell(row, column).alignment = { wrapText: true, vertical: "top" };
    }
  }
  summary.getCell("A8").value = text;
};

const buildTransactionReport = (data) => {
  const workbook = createWorkbook();
  const summary = addBaseSheet(workbook, "Executive Summary", data.report_name, data.notice);
  const patternSheet = addBaseSheet(workbook, "Pattern Summary", "Transaction Pattern Findings", "Neutral candidate counts from synthetic transactions.");
  const patternTable = writeTable(patternSheet, 4, ["pattern_label", "record_count"], data.pattern_summary, "PatternSummaryTable");
  const queueSheet = addBaseSheet(workbook, "Manual Review Queue", "Manual Review Queue", "Candidates requiring a human review step.");
  const queueColumns = ["record_id", "pattern_label", "pattern_reason", "review_status", "period", "direction", "transaction_amount"];
  const queueTable = writeTable(queueSheet, 4, queueColumns, data.review_queue, "PatternReviewQueueTable");
  const methodology = addBaseSheet(workbook, "Methodology", "Methodology and Limitations", "Fictional demonstration parameters are not professional standards.");
  writeNarrative(methodology, 4, [
    ["Methodology", "The workflow normalizes synthetic records, identifies configured duplicate and paired-flow candidates, applies fictional markers, and routes ambiguity to manual review."],
    ["Limitations", "The compact synthetic scenarios do not represent a production population or a professional decision framework."],
    ["Disclaimer", "The project does not provide tax, legal, accounting, regulatory, financial, or compliance advice."],
  ]);

  writeMetricHeaders(summary, ["Transaction Count", "Candidate Categories", "Manual Review Count", "Period Count"]);
  summary.getCell("A5").value = { formula: `SUM('Pattern Summary'!B5:B${patternTable.endRow})`, result: data.metrics.transaction_count };
  summary.getCell("C5").value = { formula: `COUNTA('Pattern Summary'!A5:A${patternTable.endRow})`, result: data.pattern_summary.length };
  summary.getCell("E5").value = { formula: `COUNTA('Manual Review Queue'!A5:A${queueTable.endRow})`, result: data.metrics.manual_review_count };
  summary.getCell("G5").value = data.metrics.period_count;
  styleMetricBlock(summary);
  addAuthorityNote(summary, "Baseline interpretation", "Candidate labels describe observable synthetic patterns. They do not represent professional conclusions.");
  return workbook;
};

const buildBankTaxReport = (data) => {
  const workbook = createWorkbook();
  const summary = addBaseSheet(workbook, "Executive Summary", data.report_name, data.notice);
  const scope = addBaseSheet(workbook, "Scope and Inputs", "Scope and Input Overview", "All records and reference inputs are independently generated synthetic examples.");
  writeNarrative(scope, 4, [
    ["Baseline Reconciliation", "Synthetic transactions are compared with synthetic evidence records using fictional date and amount parameters."],
    ["Manual Period Reference", "The period reference is a manually prepared synthetic input and is kept separate from transaction processing."],
    ["Supplemental Evidence Review", "The supplemental stage assembles appendix-only review context and does not overwrite baseline findings."],
  ]);
  const baseline = addBaseSheet(workbook, "Baseline Findings", "Baseline Reconciliation Findings", "Primary findings remain separate from supplemental review.");
  const evidence = addBaseSheet(workbook, "Evidence Matching", "Evidence Matching Results", "Neutral evidence states produced by baseline reconciliation.");
  const evidenceTable = writeTable(evidence, 4, ["evidence_status", "record_count"], data.evidence_summary, "EvidenceSummaryTable");
  const discrepancy = addBaseSheet(workbook, "Discrepancy Summary", "Discrepancy Summary", "Period comparison against a manually prepared synthetic reference.");
  writeTable(discrepancy, 4, ["period", "observed_count", "reference_count", "observed_amount", "reference_amount", "amount_difference", "discrepancy_status"], data.period_results, "DiscrepancyTable");
  const queue = addBaseSheet(workbook, "Manual Review Queue", "Manual Review Queue", "Conflicts and partial or insufficient evidence are routed for review.");
  const queueTable = writeTable(queue, 4, ["record_id", "evidence_status", "match_reason", "review_status", "period", "transaction_amount"], data.review_queue, "EvidenceReviewQueueTable");
  const supplemental = addBaseSheet(workbook, "Supplemental Review", "Supplemental Evidence Review Appendix", "This appendix does not replace baseline reconciliation findings.");
  const supplementalTable = writeTable(supplemental, 4, ["record_id", "baseline_evidence_status", "supplemental_evidence_status", "review_label", "review_status", "appendix_note"], data.supplemental_results, "SupplementalReviewTable");
  const methodology = addBaseSheet(workbook, "Methodology", "Methodology", "Configured demonstration rules produce review candidates only.");
  writeNarrative(methodology, 4, [["Methodology", "Baseline matching and period comparison run before supplemental assembly. Every threshold is read from public configuration."], ["Conflict Handling", "Conflicting evidence always routes the record to manual review."]]);
  const limitations = addBaseSheet(workbook, "Limitations", "Limitations", "The report is a portfolio demonstration.");
  writeNarrative(limitations, 4, [["Synthetic Scope", "Fictional data and compact scenarios cannot establish production behavior."], ["Human Review", "Neutral states require interpretation by a qualified reviewer in any real-world setting."]]);
  const disclaimer = addBaseSheet(workbook, "Disclaimer", "Disclaimer", "Automated outputs are descriptive review aids only.");
  writeNarrative(disclaimer, 4, [["Use Boundary", "The project does not provide tax, legal, accounting, regulatory, financial, or compliance advice."], ["Supplemental Boundary", "The supplemental appendix does not replace or revise baseline reconciliation findings."]]);
  writeNarrative(baseline, 4, [["Baseline Role", "Baseline Reconciliation is the primary public workflow stage for evidence matching and discrepancy detection."], ["Result Boundary", "Every output remains a neutral evidence state or review status."]]);

  writeMetricHeaders(summary, ["Transaction Count", "Supporting Evidence Count", "Manual Review Count", "Supplemental Rows"]);
  summary.getCell("A5").value = { formula: `SUM('Evidence Matching'!B5:B${evidenceTable.endRow})`, result: data.metrics.transaction_count };
  const supportIndex = data.evidence_summary.findIndex((row) => row.evidence_status === "supporting_evidence_found");
  const supportRow = supportIndex >= 0 ? 5 + supportIndex : 5;
  summary.getCell("C5").value = { formula: `'Evidence Matching'!B${supportRow}`, result: data.metrics.supporting_evidence_count };
  summary.getCell("E5").value = { formula: `COUNTA('Manual Review Queue'!A5:A${queueTable.endRow})`, result: data.metrics.manual_review_count };
  summary.getCell("G5").value = { formula: `COUNTA('Supplemental Review'!A5:A${supplementalTable.endRow})`, result: data.metrics.supplemental_record_count };
  styleMetricBlock(summary);
  addAuthorityNote(summary, "Report authority boundary", "Baseline Reconciliation remains the primary finding set. Supplemental Evidence Review appears only as an appendix and does not overwrite baseline findings.");
  return workbook;
};

const dataDirectory = workflow === "transaction-pattern-analysis"
  ? path.join(projectRoot, "sample_outputs", "transaction_pattern_analysis")
  : path.join(projectRoot, "sample_outputs", "bank_tax_evidence_reconciliation");
const reportData = JSON.parse(await fs.readFile(path.join(dataDirectory, "report_data.json"), "utf8"));
const workbook = workflow === "transaction-pattern-analysis" ? buildTransactionReport(reportData) : buildBankTaxReport(reportData);
const outputName = workflow === "transaction-pattern-analysis"
  ? "transaction_pattern_report.xlsx"
  : "bank_tax_evidence_review_report.xlsx";
const outputPath = path.join(dataDirectory, outputName);
await workbook.xlsx.writeFile(outputPath);

const formulas = [];
for (const sheet of workbook.worksheets) {
  sheet.eachRow((row) => row.eachCell((cell) => {
    if (cell.type === ExcelJS.ValueType.Formula) formulas.push(cell.value.formula);
  }));
}
const formulaErrors = formulas.filter((formula) => /#REF!|#DIV\/0!|#VALUE!|#NAME\?|#N\/A/.test(formula));
process.stdout.write(`${JSON.stringify({
  status: formulaErrors.length ? "fail" : "pass",
  workflow,
  output: path.relative(projectRoot, outputPath),
  worksheet_count: workbook.worksheets.length,
  worksheets: workbook.worksheets.map((sheet) => sheet.name),
  formula_error_count: formulaErrors.length,
}, null, 2)}\n`);
if (formulaErrors.length) process.exitCode = 1;
