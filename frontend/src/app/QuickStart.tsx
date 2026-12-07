import { useEffect, useState } from "react";

import { Modal } from "../design/ui";

const SEEN_KEY = "rs_seen_quickstart";

const STEPS = [
  { title: "Find your engagement", body: "Engagements lists every pentest you're on. Open one to see its scope, team and findings." },
  { title: "Review findings", body: "Each engagement's Findings tab lists what was reported, with severity, status and evidence." },
  { title: "Assign and remediate", body: "Assign a finding to a remediation owner; they track it from the Remediation page until it's fixed." },
  { title: "Request a retest", body: "Once fixed, request a retest from the finding to confirm the issue is closed." },
  { title: "Generate a report", body: "The engagement's Reports tab builds a client-ready or internal PDF at any point." },
];

export function useAutoQuickStart() {
  const [open, setOpen] = useState(false);
  useEffect(() => {
    if (!localStorage.getItem(SEEN_KEY)) setOpen(true);
  }, []);
  return [open, setOpen] as const;
}

export function QuickStart({ open, onClose }: { open: boolean; onClose: () => void }) {
  function close() {
    localStorage.setItem(SEEN_KEY, "1");
    onClose();
  }
  return (
    <Modal open={open} onClose={close} title="Quick start">
      <ol className="m-0 list-none space-y-4 p-6">
        {STEPS.map((s, i) => (
          <li key={s.title} className="flex gap-3">
            <span className="grid h-7 w-7 flex-none place-items-center rounded-full bg-raised text-sm font-semibold text-ink">{i + 1}</span>
            <div>
              <p className="m-0 font-medium text-ink">{s.title}</p>
              <p className="m-0 text-[14px] text-muted">{s.body}</p>
            </div>
          </li>
        ))}
      </ol>
      <p className="m-0 border-t border-line px-6 py-4 text-[13px] text-muted">
        Need more detail? Ask your administrator for the full user manual.
      </p>
    </Modal>
  );
}
