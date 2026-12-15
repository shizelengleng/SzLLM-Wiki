document.addEventListener('submit', event => {
  event.preventDefault()
  const form = event.target
  const chosen = form.querySelector(':checked')
  const ok = [...form.querySelectorAll('input')].every(el => el.checked === (el.dataset.key === '1'))
  form.querySelector('output').textContent = !chosen ? '请先选择答案' : ok ? '答对了' : '再看看解析'
  form.querySelector('div').hidden = !chosen
})
document.addEventListener('change', event => {
  const form = event.target.form
  if (!form) return
  form.querySelector('output').textContent = ''
  form.querySelector('div').hidden = true
})
