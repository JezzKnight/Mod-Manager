import { useEffect, useRef } from 'react'
import { Trash2 } from 'lucide-react'

export function ConfirmDelete({
  title,
  detail,
  onClose,
  onConfirm,
}: {
  title: string
  detail: string
  onClose: () => void
  onConfirm: () => void
}) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const dialog = ref.current!
    dialog.showModal()
    return () => dialog.close()
  }, [])
  return (
    <dialog ref={ref} onCancel={onClose} className="confirm-delete" aria-label={title}>
      <Trash2 size={22} color="var(--danger)" />
      <h2>{title}</h2>
      <p>{detail}</p>
      <div className="flex justify-end gap-2">
        <button className="control" onClick={onClose}>
          取消
        </button>
        <button
          className="control danger"
          onClick={() => {
            onClose()
            onConfirm()
          }}
        >
          永久删除
        </button>
      </div>
    </dialog>
  )
}
