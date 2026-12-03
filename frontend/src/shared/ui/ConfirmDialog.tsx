import { Modal } from "./Modal";

interface ConfirmDialogProps {
  open: boolean;
  title: string;
  description: string;
  confirmLabel?: string;
  onConfirm: () => void;
  onClose: () => void;
  busy?: boolean;
}

export function ConfirmDialog({ open, title, description, confirmLabel = "Удалить", onConfirm, onClose, busy }: ConfirmDialogProps) {
  return (
    <Modal title={title} open={open} onClose={onClose}>
      <div className="p-5">
        <p className="text-sm text-slate-600">{description}</p>
        <div className="mt-6 flex justify-end gap-3">
          <button type="button" onClick={onClose} className="btn-secondary">Отмена</button>
          <button type="button" onClick={onConfirm} disabled={busy} className="btn-danger">{busy ? "Удаление..." : confirmLabel}</button>
        </div>
      </div>
    </Modal>
  );
}
