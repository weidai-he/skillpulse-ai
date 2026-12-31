import { useMemo, useState } from "react";
import {
  getCoreRowModel,
  getSortedRowModel,
  getPaginationRowModel,
  useReactTable,
  flexRender,
  SortingState,
} from "@tanstack/react-table";
import { ArrowDownUp, ChevronLeft, ChevronRight } from "lucide-react";
type Cell = string | number | null | { value: string; node: React.ReactNode };
export function Table({
  headers,
  rows,
  size = 8,
  label,
}: {
  headers: string[];
  rows: Cell[][];
  size?: number;
  label: string;
}) {
  const [sorting, set] = useState<SortingState>([]);
  const columns = useMemo(
    () =>
      headers.map((h, i) => ({
        id: String(i),
        header: h,
        accessorFn: (r: Cell[]) => {
          const c = r[i];
          return c && typeof c === "object" ? c.value : c;
        },
        cell: ({ row }: { row: { original: Cell[] } }) => {
          const c = row.original[i];
          return c && typeof c === "object" ? c.node : (c ?? "—");
        },
      })),
    [headers],
  );
  // TanStack owns the table state. Leave this hook out of compiler memoization.
  // eslint-disable-next-line react-hooks/incompatible-library
  const t = useReactTable({
    data: rows,
    columns,
    state: { sorting },
    onSortingChange: set,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getPaginationRowModel: getPaginationRowModel(),
    initialState: { pagination: { pageIndex: 0, pageSize: size } },
  });
  if (!rows.length) return <p className="empty">No matching records.</p>;
  return (
    <>
      <div
        className="scroll"
        tabIndex={0}
        aria-label={label + " table"}
        role="region"
      >
        <table aria-label={label}>
          <thead>
            {t.getHeaderGroups().map((g) => (
              <tr key={g.id}>
                {g.headers.map((h) => (
                  <th
                    key={h.id}
                    aria-sort={
                      h.column.getIsSorted() === "asc"
                        ? "ascending"
                        : h.column.getIsSorted() === "desc"
                          ? "descending"
                          : "none"
                    }
                  >
                    <button onClick={h.column.getToggleSortingHandler()}>
                      {flexRender(h.column.columnDef.header, h.getContext())}
                      <ArrowDownUp />
                    </button>
                  </th>
                ))}
              </tr>
            ))}
          </thead>
          <tbody>
            {t.getRowModel().rows.map((r) => (
              <tr key={r.id}>
                {r.getVisibleCells().map((c) => (
                  <td key={c.id}>
                    {flexRender(c.column.columnDef.cell, c.getContext())}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {rows.length > size && (
        <div className="pager">
          <small>
            Page {t.getState().pagination.pageIndex + 1} of {t.getPageCount()} ·{" "}
            {rows.length} rows
          </small>
          <button
            disabled={!t.getCanPreviousPage()}
            aria-label="Previous page"
            onClick={() => t.previousPage()}
          >
            <ChevronLeft />
          </button>
          <button
            disabled={!t.getCanNextPage()}
            aria-label="Next page"
            onClick={() => t.nextPage()}
          >
            <ChevronRight />
          </button>
        </div>
      )}
    </>
  );
}
