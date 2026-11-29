import { useId } from 'react'

/** Campo de formulário com label, dica e mensagem de erro ligadas por aria. */
export default function Campo({ label, erro, dica, como = 'input', children, ...props }) {
  const id = useId()
  const idDica = `${id}-dica`
  const idErro = `${id}-erro`
  const descritores = [dica && idDica, erro && idErro].filter(Boolean).join(' ') || undefined
  const comuns = { id, 'aria-invalid': erro ? true : undefined, 'aria-describedby': descritores, ...props }

  let controle
  if (como === 'select') controle = <select {...comuns}>{children}</select>
  else if (como === 'textarea') controle = <textarea {...comuns} />
  else controle = <input {...comuns} />

  return (
    <div className={erro ? 'campo com-erro' : 'campo'}>
      <label htmlFor={id}>
        {label}
        {props.required && <span aria-hidden="true" className="obrigatorio"> *</span>}
      </label>
      {controle}
      {dica && <small id={idDica} className="dica">{dica}</small>}
      {erro && <small id={idErro} className="erro-campo">{erro}</small>}
    </div>
  )
}
