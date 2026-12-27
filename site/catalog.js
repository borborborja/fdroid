const query = document.querySelector('#query')
const copy = document.querySelector('#copy')
const address = document.querySelector('#address')
const rows = Array.from(document.querySelectorAll('li'))
const normalize = value => value.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase().trim()

query.hidden = false
query.addEventListener('input', () => {
  const keyword = normalize(query.value)
  let count = 0
  for (const row of rows) {
    row.hidden = !normalize(row.innerText || row.textContent).includes(keyword)
    if (!row.hidden) count++
  }
  document.querySelector('#amount').textContent = count
  document.querySelector('#none').hidden = count > 0
})

// Un enlace de la ayuda puede apuntar a una ficha oculta por la búsqueda.
document.querySelectorAll('.migration a').forEach(link => {
  link.addEventListener('click', () => {
    if (!document.getElementById(link.hash.slice(1))?.hidden) return
    query.value = ''
    query.dispatchEvent(new Event('input'))
  })
})

copy.hidden = false
copy.addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText(address.value)
    copy.textContent = 'Enlace copiado'
    setTimeout(() => { copy.textContent = 'Copiar enlace' }, 2500)
  } catch {
    address.closest('details').open = true
    address.focus()
    address.select()
  }
})
