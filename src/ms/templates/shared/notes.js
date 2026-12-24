// Writer's notes. Where there is room, each note gets a copy in the margin beside its paragraph.
// Otherwise, or when collapsed, it is a mark: the book layout opens it in a modal, so its pages
// never re-flow, and the scrolling layouts open it in place.
(function () {
  var notes = Array.prototype.slice.call(document.querySelectorAll('aside.note'));
  if (!notes.length) return;
  var body = document.body;
  var sheet = document.getElementById('sheet'), flow = document.getElementById('flow');
  var main = document.querySelector('main');
  var WIDTH = 190, GAP = 30, APART = 12;

  // the block a note is about: the one after it, or the one before when it ends the chapter
  function blockFor(note) {
    function skip(el, dir) {
      while (el && el.matches('aside.note, .note-holder')) el = el[dir];
      return el;
    }
    var next = skip(note.nextElementSibling, 'nextElementSibling');
    if (next && !next.matches('.footnote')) return next;
    return skip(note.previousElementSibling, 'previousElementSibling') || note.parentNode;
  }

  // where the mark goes: inside a paragraph, heading or list item, else on a line of its own
  function hostFor(block) {
    if (block.matches('p, h1, h2, h3, h4, h5, h6, li, section')) return block;
    var inner = block.querySelector('p, li');
    if (inner) return inner;
    var before = block.previousElementSibling;
    if (before && before.matches('.note-holder')) return before;
    var holder = document.createElement('div');
    holder.className = 'note-holder';
    block.parentNode.insertBefore(holder, block);
    return holder;
  }

  var groups = [], byHost = new Map();   // one group for each annotated block
  notes.forEach(function (note) {
    var host = hostFor(blockFor(note));
    var group = byHost.get(host);
    if (!group) {
      var mark = document.createElement('span');
      mark.className = 'note-mark';
      mark.textContent = '\u203b';
      host.prepend(mark);
      group = { host: host, section: note.closest('section'), mark: mark, notes: [], glosses: [] };
      byHost.set(host, group);
      groups.push(group);
    }
    var gloss = document.createElement('aside');
    gloss.className = 'gloss';
    gloss.innerHTML = '<span class="m" aria-hidden="true"></span><div class="t">' + note.innerHTML + '</div>';
    gloss.querySelector('.m').textContent = '\u203b';
    gloss.hidden = true;
    group.notes.push(note);
    group.glosses.push(gloss);
  });

  // the modal, for a clipped note or a mark tapped in a narrow book
  var modal = document.createElement('dialog');
  modal.id = 'note-modal';
  modal.setAttribute('aria-label', 'Note');
  modal.innerHTML = '<button class="close" aria-label="Close">\u00d7</button><div></div><p class="context"></p>';
  body.appendChild(modal);
  modal.querySelector('.close').onclick = function () { modal.close(); };
  modal.addEventListener('click', function (e) {
    e.stopPropagation();
    if (e.target === modal) modal.close();   // the backdrop
  });
  // keys and swipes in the modal must not turn the page underneath
  ['keydown', 'touchstart', 'touchend'].forEach(function (type) {
    modal.addEventListener(type, function (e) { e.stopPropagation(); }, { passive: true });
  });

  function open(glosses, host) {
    var list = modal.querySelector('div');
    list.replaceChildren.apply(list, glosses.map(function (gloss) {
      var entry = document.createElement('div');
      entry.className = 'entry';
      entry.innerHTML = gloss.querySelector('.t').innerHTML;
      return entry;
    }));
    var copy = host.cloneNode(true);
    Array.prototype.forEach.call(copy.querySelectorAll('.note-mark, aside'), function (el) { el.remove(); });
    var words = host.matches('section') ? [] : copy.textContent.trim().split(/\s+/).filter(Boolean);
    var context = modal.querySelector('.context');
    context.textContent = words.slice(0, 12).join(' ') + (words.length > 12 ? ' \u2026' : '');
    context.hidden = !words.length;
    modal.showModal();
  }

  function pressed(e, action) {
    if (e.key !== 'Enter' && e.key !== ' ') return;
    e.preventDefault();
    e.stopPropagation();
    action();
  }

  var margin, allOpen;   // whether there is a margin here, and whether notes start out open
  function key() { return margin ? 'notes-wide' : 'notes-narrow'; }   // remembered separately
  function isOpen(group) { return group.open === undefined ? allOpen : group.open; }

  // what clicking a mark does; nothing when its note is already beside it
  function actionFor(group) {
    if (sheet) {
      if (margin && allOpen) return null;
      return function () { open(group.glosses, group.host); };
    }
    if (margin && allOpen) return null;
    return function () {
      var before = group.mark.getBoundingClientRect().top;
      group.open = !isOpen(group);
      place();
      // a note opening above its paragraph shouldn't move what you just clicked
      window.scrollBy(0, group.mark.getBoundingClientRect().top - before);
    };
  }

  groups.forEach(function (group) {
    function light(on) {
      group.host.classList.toggle('note-lit', on);
    }
    function act() {
      var action = actionFor(group);
      if (action) action();
    }
    group.mark.addEventListener('click', act);
    group.mark.addEventListener('keydown', function (e) { if (actionFor(group)) pressed(e, act); });
    group.mark.onmouseenter = function () { group.glosses.forEach(function (g) { g.classList.add('note-lit'); }); };
    group.mark.onmouseleave = function () { group.glosses.forEach(function (g) { g.classList.remove('note-lit'); }); };
    group.glosses.forEach(function (gloss) {
      function expand() {
        if (gloss.classList.contains('long')) open([gloss], group.host);
      }
      gloss.onmouseenter = function () { light(true); };
      gloss.onmouseleave = function () { light(false); };
      gloss.addEventListener('click', function (e) { if (!e.target.closest('a')) expand(); });
      gloss.addEventListener('keydown', function (e) { if (e.target === gloss) pressed(e, expand); });
    });
  });

  // Stack the notes of one margin, each level with its paragraph. A note may push the next
  // down by a few lines; past that it is clipped, and so is one that would run off the page.
  function stack(items, top, bottom) {
    if (!items.length) return;
    var line = parseFloat(getComputedStyle(items[0].gloss).fontSize) * 1.45;
    var sets = [];
    items.forEach(function (item) {
      item.gloss.classList.remove('long');
      item.gloss.removeAttribute('tabindex');
      item.gloss.querySelector('.t').style.maxHeight = '';
      item.height = item.gloss.offsetHeight;
      var last = sets[sets.length - 1];
      if (last && Math.abs(last.want - item.want) < 2) last.items.push(item);
      else sets.push({ want: item.want, items: [item] });
    });
    var floor = top;
    sets.forEach(function (set, i) {
      var start = Math.max(set.want, floor);
      var limit = i + 1 < sets.length ? Math.min(bottom, sets[i + 1].want + line * 3 - APART) : bottom;
      var room = limit - start - APART * (set.items.length - 1);
      var heights = set.items.map(function (x) { return x.height; }).sort(function (a, b) { return a - b; });
      var cap = Infinity;   // short notes keep their height; long ones share what is left
      for (var k = 0; k < heights.length; k++) {
        var share = room / (heights.length - k);
        if (heights[k] > share) { cap = Math.max(share, line * 3); break; }
        room -= heights[k];
      }
      set.items.forEach(function (item) {
        if (item.height > cap + 1) {
          item.gloss.querySelector('.t').style.maxHeight = Math.floor(cap / line) * line + 'px';
          item.gloss.classList.add('long');
          item.gloss.tabIndex = 0;
          item.height = item.gloss.offsetHeight;
        }
        item.top = Math.max(set.want, floor);
        floor = item.top + item.height + APART;
      });
    });
    var end = bottom;   // still too tall: move the stack up
    for (var n = items.length - 1; n >= 0; n--) {
      items[n].top = Math.min(items[n].top, end - items[n].height);
      end = items[n].top - APART;
    }
    items.forEach(function (item) { item.gloss.style.top = item.top + 'px'; });
  }

  function hideGlosses() {
    groups.forEach(function (group) { group.glosses.forEach(function (g) { g.hidden = true; }); });
  }

  var button = document.createElement('button');
  button.className = 'tool';
  button.id = 'toggle-notes';
  button.title = 'Open or collapse all notes (n)';
  button.setAttribute('aria-label', 'Open or collapse all notes');
  button.textContent = '\u203b';
  button.onclick = function () {
    try { localStorage.setItem(key(), allOpen ? 'collapsed' : 'open'); } catch (e) {}
    allOpen = !allOpen;
    groups.forEach(function (group) { delete group.open; });
    place(true);
  };
  body.appendChild(button);

  // work out what this width allows; `keep` holds on to the choice just made with the button
  function setMode(hasMargin, keep) {
    if (hasMargin !== margin) {
      groups.forEach(function (group) { delete group.open; });
      margin = hasMargin;
      keep = false;
    }
    if (!keep) {
      var saved = null;
      try { saved = localStorage.getItem(key()); } catch (e) {}
      allOpen = saved ? saved === 'open' : margin;
    }
    var marks = !!sheet && !(margin && allOpen);   // book marks that open the modal
    body.classList.toggle('notes-margin', margin);
    body.classList.toggle('notes-marks', marks);
    body.classList.toggle('notes-inline', !sheet && !margin);
    body.classList.toggle('notes-collapsed', !allOpen);
    button.hidden = !!sheet && !margin;   // a narrow book has nothing to open out
    button.setAttribute('aria-pressed', String(allOpen));
    groups.forEach(function (group) {
      var live = !!actionFor(group);
      group.mark.classList.toggle('live', live);
      if (live) {
        group.mark.tabIndex = 0;
        group.mark.setAttribute('role', 'button');
        group.mark.setAttribute('aria-label', 'Show note');
      } else {
        ['tabindex', 'role', 'aria-label'].forEach(function (a) { group.mark.removeAttribute(a); });
      }
      if (live && !sheet) group.mark.setAttribute('aria-expanded', String(isOpen(group)));
      else group.mark.removeAttribute('aria-expanded');
      group.notes.forEach(function (note) { note.classList.toggle('open', !margin && isOpen(group)); });
    });
  }

  // book layout: the notes sit on the desk, beside the pages now showing
  function placeBook(keep) {
    var state = window.msPage;
    if (!state) return;
    setMode(state.noteWidth > 0, keep === true);
    hideGlosses();
    if (!margin || !allOpen) return;
    var box = sheet.getBoundingClientRect(), pages = flow.getBoundingClientRect();
    var clipTop = document.getElementById('clip').getBoundingClientRect().top - box.top;
    var sides = { left: [], right: [] };
    groups.forEach(function (group) {
      var rect = group.host.getClientRects()[0];
      if (!rect) return;
      // measured against the strip of pages, so a page turn still in motion doesn't matter
      var page = Math.floor((rect.left - pages.left + 1) / state.step);
      if (page < state.start || page >= state.start + state.up) return;
      var right = state.up === 1 || page > state.start;
      group.glosses.forEach(function (gloss) {
        gloss.hidden = false;
        gloss.style.width = state.noteWidth + 'px';
        gloss.style.left = (right ? box.width + 24 : -state.noteWidth - 14) + 'px';
        sheet.appendChild(gloss);
        sides[right ? 'right' : 'left'].push({ gloss: gloss, want: clipTop + rect.top - pages.top + 3 });
      });
    });
    var top = Math.max(0, 68 - box.top);   // clear of the corner buttons
    stack(sides.left, top, box.height - 16);
    stack(sides.right, top, box.height - 16);
  }

  // chapters and scroll layouts: the notes go in a margin beside the column of text
  function placeFlow(keep) {
    // the room to the right of the text, wherever the layout has put it
    var column = [].find.call(document.querySelectorAll('.titlepage, section.chapter'), function (el) {
      return el.getClientRects().length;
    }) || main;
    var spare = document.documentElement.clientWidth - column.getBoundingClientRect().right - GAP - 14;
    setMode(spare >= 120, keep === true);
    hideGlosses();
    if (!margin) return;
    var width = Math.min(WIDTH, spare);
    var sections = new Map();
    groups.forEach(function (group) {
      var section = group.section;
      if (!section.getClientRects().length || !isOpen(group)) return;   // not showing
      var box = section.getBoundingClientRect();
      section.style.position = 'relative';
      group.glosses.forEach(function (gloss) {
        gloss.hidden = false;
        gloss.style.width = width + 'px';
        gloss.style.left = box.width + GAP + 'px';
        section.appendChild(gloss);
        if (!sections.has(section)) sections.set(section, []);
        var want = group.host.getBoundingClientRect().top - box.top + 3;
        sections.get(section).push({ gloss: gloss, want: want });
      });
    });
    sections.forEach(function (items, section) {
      var after = section.nextElementSibling;
      while (after && !after.matches('section.chapter')) after = after.nextElementSibling;
      // notes never make the page longer: the last ones stop where the page already ends,
      // and any that don't fit are clipped
      var bottom = after && after.getClientRects().length ? section.offsetHeight + 80
        : main.getBoundingClientRect().bottom - section.getBoundingClientRect().top - 16;
      stack(items, 0, bottom);
    });
  }

  var place = sheet && flow ? placeBook : placeFlow;
  document.addEventListener('keydown', function (e) {
    if (e.key === 'n' && !e.metaKey && !e.ctrlKey && !e.altKey && !button.hidden) button.click();
  });

  document.addEventListener('ms:show', function () { place(); });
  if (!sheet && main) {
    // the window resizing, or the contents sidebar opening and closing
    new ResizeObserver(function () { requestAnimationFrame(function () { place(); }); }).observe(main);
  }
  place();
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { place(); });
})();
