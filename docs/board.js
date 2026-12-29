// SPDX-License-Identifier: 0BSD
'use strict'
function selectEvidence(view) {
  for (const button of document.querySelectorAll('[data-view]'))
    button.setAttribute('aria-pressed',String(view===button.dataset.view))
  for (const group of document.querySelectorAll('#papers .action')) {
    for (const paper of group.querySelectorAll('.paper'))
      paper.hidden=view!=='All' && view!==paper.dataset.state
    group.hidden=!group.querySelector('.paper:not([hidden])')
  }
}
for (const control of document.querySelectorAll('[data-view],[data-jump]'))
  control.addEventListener('click',()=>selectEvidence(control.dataset.view||control.dataset.jump))
