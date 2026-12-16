/** "Show as table" disclosure, so every charted value is reachable without hovering. */
export default function TableView({ caption, columns, rows }) {
  return (
    <details className="mt-4 text-sm">
      <summary className="cursor-pointer text-xs font-medium text-slate-400 hover:text-slate-200">Show as table</summary>
      <div className="mt-3 overflow-x-auto">
        <table className="w-full text-left text-sm">
          <caption className="sr-only">{caption}</caption>
          <thead className="text-xs text-slate-400">
            <tr>
              {columns.map((column) => (
                <th key={column.key} scope="col" className={`py-1.5 pr-4 font-medium ${column.numeric ? 'text-right' : ''}`}>
                  {column.label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-white/5 text-slate-200">
            {rows.map((row) => (
              <tr key={row.key}>
                {columns.map((column) => (
                  <td key={column.key} className={`py-1.5 pr-4 ${column.numeric ? 'text-right tabular-nums' : ''}`}>
                    {row[column.key]}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  );
}
