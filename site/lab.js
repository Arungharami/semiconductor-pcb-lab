const steps = [...document.querySelectorAll('.workflow details')];
steps.slice(1).forEach(step => { step.open = false; });

let printState = [];
window.addEventListener('beforeprint', () => {
  printState = steps.map(step => step.open);
  steps.forEach(step => { step.open = true; });
});
window.addEventListener('afterprint', () => {
  steps.forEach((step, index) => { step.open = printState[index]; });
});
