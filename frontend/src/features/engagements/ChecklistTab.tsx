import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, Trash2 } from "lucide-react";

import { useAuth } from "../../api/auth";
import { api } from "../../api/client";
import type { ChecklistItem, Engagement } from "../../api/types";
import {
  Alert, Button, ConfirmDialog, EmptyState, ErrorNote, ErrorState, Field, fieldError, formatDay, LoadingRows, Modal, TextInput,
} from "../../design/ui";

const noFieldErrors = (e: unknown) => (e && !Object.keys((e as { fields?: object }).fields ?? {}).length ? e : null);

export function ChecklistTab({ eng }: { eng: Engagement }) {
  const { can } = useAuth();
  const qc = useQueryClient();
  const [adding, setAdding] = useState(false);
  const [removing, setRemoving] = useState<ChecklistItem | null>(null);
  const key = ["eng-checklist", eng.id];
  const q = useQuery({ queryKey: key, queryFn: () => api<ChecklistItem[]>("GET", `/engagements/${eng.id}/checklist`) });
  const refresh = () => {
    void qc.invalidateQueries({ queryKey: key });
    void qc.invalidateQueries({ queryKey: ["history", eng.id] });
    void qc.invalidateQueries({ queryKey: ["dashboard"] });
  };
  const toggle = useMutation({ mutationFn: (i: ChecklistItem) => api("PATCH", `/engagements/${eng.id}/checklist/${i.id}`, { done: !i.done }), onSuccess: refresh });
  const remove = useMutation({ mutationFn: (i: ChecklistItem) => api("DELETE", `/engagements/${eng.id}/checklist/${i.id}`), onSuccess: () => { refresh(); setRemoving(null); } });
  const writable = can("engagement_checklist.manage") && !eng.archived_at;

  return (
    <div className="space-y-4">
      {eng.archived_at && <Alert tone="warn">This engagement is archived. It is read-only.</Alert>}
      <div className="card overflow-hidden">
        {writable && <div className="flex justify-end border-b border-line p-4"><Button variant="primary" onClick={() => setAdding(true)}><Plus size={18} aria-hidden /> Add item</Button></div>}
        {q.isPending && <LoadingRows rows={3} />}
        {q.isError && <ErrorState error={q.error} onRetry={() => void q.refetch()} />}
        {q.data && q.data.length === 0 && <EmptyState title="No checklist items" body="Track to-dos for this engagement: schedule a meeting, draft an email, follow up. Give each one a due date." />}
        {q.data && q.data.length > 0 && (
          <ul className="m-0 list-none divide-y divide-line p-0">
            {q.data.map((i) => (
              <li key={i.id} className="flex flex-wrap items-center justify-between gap-3 p-4">
                <label className="flex min-w-0 items-center gap-3">
                  <input type="checkbox" checked={i.done} disabled={!writable || toggle.isPending} onChange={() => toggle.mutate(i)} />
                  <span className="min-w-0">
                    <p className={`m-0 font-medium ${i.done ? "text-muted line-through" : ""}`}>{i.title}</p>
                    {i.due_date && <p className="m-0 text-[14px] text-muted">Due {formatDay(i.due_date)}</p>}
                  </span>
                </label>
                {writable && <Button size="sm" variant="danger" aria-label={`Delete ${i.title}`} onClick={() => { remove.reset(); setRemoving(i); }}><Trash2 size={16} aria-hidden /></Button>}
              </li>
            ))}
          </ul>
        )}
      </div>
      {adding && <ChecklistForm eng={eng} onClose={() => setAdding(false)} onDone={refresh} />}
      <ConfirmDialog open={!!removing} title="Delete checklist item" body={removing ? `"${removing.title}" is removed from this engagement.` : ""} confirmLabel="Delete" danger busy={remove.isPending} error={remove.error} onConfirm={() => removing && remove.mutate(removing)} onClose={() => setRemoving(null)} />
    </div>
  );
}

function ChecklistForm({ eng, onClose, onDone }: { eng: Engagement; onClose: () => void; onDone: () => void }) {
  const [title, setTitle] = useState("");
  const [dueDate, setDueDate] = useState("");
  const save = useMutation({
    mutationFn: () => api("POST", `/engagements/${eng.id}/checklist`, { title, due_date: dueDate || null }),
    onSuccess: () => { onDone(); onClose(); },
  });
  return (
    <Modal open onClose={onClose} title="Add checklist item">
      <form className="space-y-5 p-6" onSubmit={(e: FormEvent) => { e.preventDefault(); save.mutate(); }}>
        <ErrorNote error={noFieldErrors(save.error)} />
        <Field label="Title" error={fieldError(save.error, "title")}>{(p) => <TextInput {...p} required maxLength={300} value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Schedule kickoff meeting" />}</Field>
        <Field label="Due date" hint="Optional" error={fieldError(save.error, "due_date")}>{(p) => <TextInput {...p} type="date" value={dueDate} onChange={(e) => setDueDate(e.target.value)} />}</Field>
        <div className="flex justify-end gap-3"><Button type="button" onClick={onClose}>Cancel</Button><Button type="submit" variant="primary" loading={save.isPending} disabled={!title.trim()}>Add item</Button></div>
      </form>
    </Modal>
  );
}
