"""Keeps the start of a new answer in view until the user scrolls; the chat container would jump to its end."""
import inspect

import streamlit as st

SCRIPT = """<script data-turn="%s">
(() => {
  const page = window.parent || window, doc = page.document;
  const find = () => doc.querySelector('.st-key-answer_%s');
  let stop = false, last = null;
  const cancel = () => { stop = true; };
  ['wheel', 'touchstart', 'keydown', 'mousedown'].forEach(e => page.addEventListener(e, cancel, {once: true, passive: true}));
  const end = Date.now() + 2500;
  const step = () => {
    const target = find();
    if (stop || Date.now() > end) return;
    if (target) {
      let box = target.parentElement;
      while (box && !(box.scrollHeight > box.clientHeight + 4 && /auto|scroll/.test(page.getComputedStyle(box).overflowY))) box = box.parentElement;
      if (box) {
        const top = box.scrollTop + target.getBoundingClientRect().top - box.getBoundingClientRect().top - 8;
        if (last === null || Math.abs(box.scrollTop - top) > 2) box.scrollTop = last = top;
      }
    }
    setTimeout(step, 80);
  };
  step();
})();
</script>"""


def scroll_to_answer(index):
    """Run once, right after the answer with key `answer_<index>` is added."""
    script = SCRIPT % (index, index)
    if 'unsafe_allow_javascript' in inspect.signature(st.html).parameters:
        st.html(script, unsafe_allow_javascript=True)
    else:  # Older Streamlit: a hidden same-origin frame reaches the page through window.parent.
        import streamlit.components.v1 as components
        components.html(script, height=0)
