// Native slides tables. Values and geometry belong to the caller. Widths are 96 dpi px.
// The first row is the header. Use cellStyle for other backends or custom spans.
const line = (width, fill) => ({ width, fill, style: 'solid' });

export function cellStyle(kind, r, c, rows, cols) {
  if (!['C','E'].includes(kind) || ![r,c,rows,cols].every(Number.isInteger) ||
      rows < 2 || cols < 1 || r < 0 || r >= rows || c < 0 || c >= cols) {
    throw new RangeError('Expected C or E with one header row and valid zero-based cell indices');
  }
  const head = r === 0;
  let fill = '#FFFFFF', color = head || !c ? '#181818' : '#161616';
  // Define each edge once by its grid index, so adjacent cells agree.
  function edge(horizontal, i) {
    if (kind === 'C') {
      if (horizontal && (i === 0 || i === rows)) return line(2.1, '#212121');
      if (horizontal && i === 1) return line(1, '#212121');
    } else {
      if (!horizontal && !head && i === 1 && cols > 1) return line(1.15, '#345467');
      if (horizontal && i === rows) return line(1.7, '#345467');
      if (horizontal && i > 1) return line(0.86, '#788A92');
    }
    return line(0, 'none');
  }
  if (kind === 'C' && !head && r % 2 === 0) fill = '#EFEFEF';
  if (kind === 'E' && head) { fill = '#B9D5E9'; color = '#17374D'; }
  return { fill, color, bold: head, borders: {
    top: edge(true, r), bottom: edge(true, r+1), left: edge(false, c), right: edge(false, c+1)
  }};
}

// Use on a new unmerged table. Existing charts, emphasis and merged headers need local edits.
export function styleTable(table, kind) {
  const {rowCount: rows, columnCount: cols} = table;
  cellStyle(kind, 0, 0, rows, cols);
  for (let r=0; r<rows; r++) for (let c=0; c<cols; c++) {
    const v = table.getCell(r,c);
    if (v.gridSpan>1 || v.rowSpan>1 || v.horizontalMerge || v.verticalMerge)
      throw new Error('Apply cellStyle to visible boundaries of merged cells individually');
  }
  table.styleOptions = {headerRow:false, totalRow:false, firstColumn:false, lastColumn:false,
                        bandedRows:false, bandedColumns:false};
  for (let r=0; r<rows; r++) for (let c=0; c<cols; c++) {
    const cell = table.getCell(r,c);
    const s = cellStyle(kind,r,c,rows,cols);
    cell.fill = s.fill;
    cell.borders = s.borders;
    cell.text.color = s.color;
    cell.text.bold = s.bold;
  }
  return table;
}

