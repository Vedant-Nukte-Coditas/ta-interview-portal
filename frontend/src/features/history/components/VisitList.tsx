import { useState } from 'react'
import { useMe } from '@/features/accounts/api'
import type { VisitRow } from '../api'
import { EditVisitDialog } from './EditVisitDialog'
import { VisitDetailDialog } from './VisitDetailDialog'
import { VisitTable } from './VisitTable'

/** A table of visits with its detail and edit dialogs. Shared by every TA history page. */
export function VisitList({ rows, emptyText }: { rows: VisitRow[]; emptyText: string }) {
  const { data: me } = useMe()
  const [detail, setDetail] = useState<VisitRow | null>(null)
  const [editing, setEditing] = useState<VisitRow | null>(null)
  if (!me) return null

  if (rows.length === 0) return <p className="text-sm text-neutral-500">{emptyText}</p>

  return (
    <>
      <VisitTable rows={rows} timeZone={me.office_time_zone} onOpen={setDetail} />
      <VisitDetailDialog
        row={detail}
        timeZone={me.office_time_zone}
        onClose={() => setDetail(null)}
        onEdit={(row) => {
          setDetail(null)
          setEditing(row)
        }}
      />
      <EditVisitDialog row={editing} onClose={() => setEditing(null)} />
    </>
  )
}
