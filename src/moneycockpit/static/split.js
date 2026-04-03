// split.js – Transaction split editor for CSV import preview

// State per original row index
const _splitState = {};

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function _escAttr(str) {
  return String(str || '')
    .replace(/&/g, '&amp;')
    .replace(/"/g, '&quot;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');
}

function _buildCategoryOptions(selectedId) {
  const cats = window.IMPORT_CATEGORIES || [];
  let html = '<option value="">– keine –</option>';
  for (const cat of cats) {
    const sel = String(cat.id) === String(selectedId) ? ' selected' : '';
    html += `<option value="${_escAttr(cat.id)}"${sel}>${_escAttr(cat.name)}</option>`;
  }
  return html;
}

function _buildAccountOptions(selectedId) {
  const accs = window.IMPORT_ACCOUNTS || [];
  let html = '<option value="">– Zielkonto wählen –</option>';
  for (const acc of accs) {
    const sel = String(acc.id) === String(selectedId) ? ' selected' : '';
    html += `<option value="${_escAttr(acc.id)}"${sel}>${_escAttr(acc.name)}</option>`;
  }
  return html;
}

function _accountName(id) {
  const accs = window.IMPORT_ACCOUNTS || [];
  const found = accs.find(a => String(a.id) === String(id));
  return found ? found.name : String(id);
}

const _INPUT_CLASS =
  'rounded border border-gray-200 px-2 py-1 text-sm ' +
  'focus:border-indigo-400 focus:outline-none focus:ring-1 focus:ring-indigo-400';

function _buildSplitLineHTML(rowIndex, description, categoryId, isTransfer) {
  const categoryField = isTransfer
    ? '' // transfers have no per-line category
    : `<select class="split-category ${_INPUT_CLASS}">
         ${_buildCategoryOptions(categoryId)}
       </select>`;

  return `
    <div class="split-line flex items-center gap-2 flex-wrap">
      <input type="number" class="split-amount w-28 ${_INPUT_CLASS}"
        placeholder="0,00" step="0.01" min="0.01"
        oninput="updateSplitTotal(${rowIndex})" />
      <input type="text" class="split-description w-48 ${_INPUT_CLASS}"
        placeholder="Beschreibung" value="${_escAttr(description)}" />
      ${categoryField}
      <button type="button" onclick="removeSplitLine(${rowIndex}, this)"
        class="text-gray-400 hover:text-red-500 transition-colors flex-shrink-0"
        title="Zeile entfernen">
        <i data-lucide="trash-2" class="w-4 h-4 pointer-events-none"></i>
      </button>
    </div>`;
}

// ---------------------------------------------------------------------------
// Type toggle (called from preview table's type <select> onchange)
// ---------------------------------------------------------------------------

function onTypeChange(selectEl) {
  const td = selectEl.closest('td').nextElementSibling.nextElementSibling; // skip Beschreibung, get Kategorie td
  // Actually: type is col 4 (0-based: 3). Category/Zielkonto is col 6 (0-based: 5).
  // Use the row to find the spans by class instead:
  const row = selectEl.closest('tr');
  const catField = row.querySelector('.cat-field');
  const taField  = row.querySelector('.ta-field');
  if (!catField || !taField) return;

  if (selectEl.value === 'transfer') {
    catField.classList.add('hidden');
    taField.classList.remove('hidden');
  } else {
    catField.classList.remove('hidden');
    taField.classList.add('hidden');
  }
}

// ---------------------------------------------------------------------------
// Public API
// ---------------------------------------------------------------------------

function openSplitEditor(rowIndex) {
  const row = document.getElementById(`preview-row-${rowIndex}`);
  if (!row) return;

  // Prevent double-opening
  if (document.getElementById(`split-editor-${rowIndex}`)) return;

  const originalAmount = parseFloat(row.querySelector('[name="row_amount"]').value) || 0;
  const date = row.querySelector('[name="row_date"]').value;
  const type_ = row.querySelector('[name="row_type"]').value;
  const description = row.querySelector('[name="row_description"]').value;
  const categoryId = row.querySelector('[name="row_category_id"]').value;
  const toAccountIdEl = row.querySelector('[name="row_to_account_id"]');
  const toAccountId = toAccountIdEl ? toAccountIdEl.value : '';
  const checkbox = row.querySelector('[name="excluded_rows"]');
  const statusCell = document.getElementById(`status-cell-${rowIndex}`);
  const actionCell = document.getElementById(`action-cell-${rowIndex}`);

  _splitState[rowIndex] = {
    originalAmount,
    date,
    type_,
    description,
    categoryId,
    toAccountId,
    wasDuplicate: checkbox ? checkbox.checked : false,
    originalStatusHTML: statusCell ? statusCell.innerHTML : '',
    originalActionHTML: actionCell ? actionCell.innerHTML : '',
  };

  const isTransfer = type_ === 'transfer';
  const origFormatted = originalAmount.toLocaleString('de-DE', { minimumFractionDigits: 2 });

  const transferHint = isTransfer
    ? `<span class="text-sm text-gray-500">
         Zielkonto: <strong>${_escAttr(_accountName(toAccountId))}</strong>
         (wird für alle Splits übernommen)
       </span>`
    : '';

  const editorRow = document.createElement('tr');
  editorRow.id = `split-editor-${rowIndex}`;
  editorRow.className = 'bg-indigo-50/60';
  editorRow.innerHTML = `
    <td colspan="8" class="px-4 py-4 border-l-4 border-indigo-400">
      <div class="space-y-3">
        <div class="flex items-center flex-wrap gap-x-6 gap-y-1 text-sm">
          <span class="text-gray-600">
            Originalbetrag: <strong>${origFormatted}&thinsp;€</strong>
          </span>
          <span id="split-total-${rowIndex}" class="font-medium text-amber-600">
            Σ 0,00&thinsp;€ / ${origFormatted}&thinsp;€ – Betrag noch nicht verteilt
          </span>
          ${transferHint}
        </div>
        <div id="split-lines-${rowIndex}" class="space-y-2">
          ${_buildSplitLineHTML(rowIndex, description, categoryId, isTransfer)}
          ${_buildSplitLineHTML(rowIndex, description, categoryId, isTransfer)}
        </div>
        <div class="flex items-center gap-3">
          <button type="button" onclick="addSplitLine(${rowIndex})"
            class="text-xs text-indigo-600 hover:underline">
            + Zeile hinzufügen
          </button>
          <button type="button" id="split-confirm-${rowIndex}"
            onclick="confirmSplit(${rowIndex})"
            disabled
            class="rounded bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white
                   hover:bg-indigo-700 disabled:opacity-40 disabled:cursor-not-allowed
                   transition-colors">
            Bestätigen
          </button>
          <button type="button" onclick="cancelSplit(${rowIndex})"
            class="rounded border border-gray-300 px-3 py-1.5 text-xs font-medium
                   text-gray-700 hover:bg-gray-50 transition-colors">
            Abbrechen
          </button>
        </div>
      </div>
    </td>`;

  row.insertAdjacentElement('afterend', editorRow);
  row.classList.add('opacity-50');

  if (typeof lucide !== 'undefined') lucide.createIcons();
}

function cancelSplit(rowIndex) {
  const editorRow = document.getElementById(`split-editor-${rowIndex}`);
  if (editorRow) editorRow.remove();

  const row = document.getElementById(`preview-row-${rowIndex}`);
  if (row) row.classList.remove('opacity-50');

  delete _splitState[rowIndex];
}

function addSplitLine(rowIndex) {
  const container = document.getElementById(`split-lines-${rowIndex}`);
  if (!container) return;
  const state = _splitState[rowIndex] || {};
  const isTransfer = state.type_ === 'transfer';
  const wrapper = document.createElement('div');
  wrapper.innerHTML = _buildSplitLineHTML(
    rowIndex, state.description || '', state.categoryId || '', isTransfer
  );
  container.appendChild(wrapper.firstElementChild);
  if (typeof lucide !== 'undefined') lucide.createIcons();
}

function removeSplitLine(rowIndex, btn) {
  const container = document.getElementById(`split-lines-${rowIndex}`);
  if (!container) return;
  const lines = container.querySelectorAll('.split-line');
  if (lines.length <= 2) return; // minimum 2 lines
  btn.closest('.split-line').remove();
  const state = _splitState[rowIndex] || {};
  _updateTotal(rowIndex, state.originalAmount || 0);
}

function updateSplitTotal(rowIndex) {
  const state = _splitState[rowIndex] || {};
  _updateTotal(rowIndex, state.originalAmount || 0);
}

function _updateTotal(rowIndex, originalAmount) {
  const container = document.getElementById(`split-lines-${rowIndex}`);
  if (!container) return;

  let total = 0;
  container.querySelectorAll('.split-amount').forEach(input => {
    total += parseFloat(input.value) || 0;
  });

  const totalEl = document.getElementById(`split-total-${rowIndex}`);
  const confirmBtn = document.getElementById(`split-confirm-${rowIndex}`);
  if (!totalEl || !confirmBtn) return;

  const formatted = total.toLocaleString('de-DE', { minimumFractionDigits: 2 });
  const origFormatted = originalAmount.toLocaleString('de-DE', { minimumFractionDigits: 2 });
  // Compare in cents to avoid floating-point issues
  const diff = Math.round(total * 100) - Math.round(originalAmount * 100);

  if (diff === 0) {
    totalEl.innerHTML = `Σ ${formatted}&thinsp;€ / ${origFormatted}&thinsp;€`;
    totalEl.className = 'font-medium text-green-600';
    confirmBtn.disabled = false;
  } else if (diff > 0) {
    totalEl.innerHTML = `Σ ${formatted}&thinsp;€ / ${origFormatted}&thinsp;€ – Betrag überschritten`;
    totalEl.className = 'font-medium text-red-600';
    confirmBtn.disabled = true;
  } else {
    totalEl.innerHTML = `Σ ${formatted}&thinsp;€ / ${origFormatted}&thinsp;€ – Betrag noch nicht verteilt`;
    totalEl.className = 'font-medium text-amber-600';
    confirmBtn.disabled = true;
  }
}

function confirmSplit(rowIndex) {
  const state = _splitState[rowIndex];
  if (!state) return;

  const container = document.getElementById(`split-lines-${rowIndex}`);
  if (!container) return;

  const isTransfer = state.type_ === 'transfer';

  // Collect split line data
  const splits = [];
  container.querySelectorAll('.split-line').forEach(line => {
    const catEl = line.querySelector('.split-category');
    splits.push({
      amount: parseFloat(line.querySelector('.split-amount').value) || 0,
      description: line.querySelector('.split-description').value,
      categoryId: catEl ? catEl.value : '',
    });
  });

  // Remove editor row
  const editorRow = document.getElementById(`split-editor-${rowIndex}`);
  if (editorRow) editorRow.remove();

  const row = document.getElementById(`preview-row-${rowIndex}`);
  if (!row) return;

  // Mark original row as excluded
  const checkbox = row.querySelector('[name="excluded_rows"]');
  if (checkbox) checkbox.checked = true;

  // Style original row as "Aufgeteilt"
  row.classList.remove('opacity-50', 'bg-amber-50');
  row.classList.add('opacity-60', 'bg-gray-50');

  // Update status cell
  const statusCell = document.getElementById(`status-cell-${rowIndex}`);
  if (statusCell) {
    statusCell.innerHTML =
      '<span class="inline-flex items-center gap-1 text-xs text-indigo-600 font-medium">Aufgeteilt</span>';
  }

  // Clear action cell of original row
  const actionCell = document.getElementById(`action-cell-${rowIndex}`);
  if (actionCell) actionCell.innerHTML = '';

  // Insert N split rows after the original row
  let prevEl = row;
  splits.forEach((split, i) => {
    const splitRow = document.createElement('tr');
    splitRow.className =
      'split-result-row border-l-4 border-indigo-400 ' +
      (i % 2 === 0 ? 'bg-indigo-50/30' : 'bg-white');
    splitRow.dataset.splitGroup = rowIndex;

    const revertCell = i === 0
      ? `<button type="button" onclick="revertSplit(${rowIndex})"
           class="text-xs text-gray-500 hover:text-indigo-600 hover:underline whitespace-nowrap">
           Aufteilen rückgängig
         </button>`
      : '';

    // Category cell: either category select or to_account select depending on type
    const categoryOrAccount = isTransfer
      ? `<input type="hidden" name="extra_row_to_account_id" value="${_escAttr(state.toAccountId)}" />
         <span class="text-sm text-gray-500">${_escAttr(_accountName(state.toAccountId))}</span>`
      : `<select name="extra_row_category_id" class="${_INPUT_CLASS}">
           ${_buildCategoryOptions(split.categoryId)}
         </select>
         <input type="hidden" name="extra_row_to_account_id" value="" />`;

    const typeOptions = isTransfer
      ? `<option value="transfer" selected>Umbuchung</option>`
      : `<option value="expense"${state.type_ === 'expense' ? ' selected' : ''}>Ausgabe</option>
         <option value="income"${state.type_ === 'income' ? ' selected' : ''}>Einnahme</option>`;

    splitRow.innerHTML = `
      <td class="px-3 py-2"></td>
      <td class="px-3 py-2">
        <input type="date" name="extra_row_date" value="${_escAttr(state.date)}" required
          class="w-36 ${_INPUT_CLASS}" />
      </td>
      <td class="px-3 py-2">
        <input type="number" name="extra_row_amount"
          value="${_escAttr(split.amount.toFixed(2))}"
          step="0.01" min="0.01" required
          class="w-28 ${_INPUT_CLASS}" />
      </td>
      <td class="px-3 py-2">
        <select name="extra_row_type" class="${_INPUT_CLASS}">
          ${typeOptions}
        </select>
      </td>
      <td class="px-3 py-2">
        <input type="text" name="extra_row_description"
          value="${_escAttr(split.description)}"
          class="w-48 ${_INPUT_CLASS}" />
      </td>
      <td class="px-3 py-2">
        ${categoryOrAccount}
      </td>
      <td class="px-3 py-2 whitespace-nowrap">
        <span class="inline-flex items-center gap-1 text-xs text-indigo-600">Aufgeteilt</span>
      </td>
      <td class="px-3 py-2">${revertCell}</td>`;

    prevEl.insertAdjacentElement('afterend', splitRow);
    prevEl = splitRow;
  });

  _splitState[rowIndex] = { ...state, confirmed: true };
}

function revertSplit(rowIndex) {
  // Remove all split result rows for this group
  document.querySelectorAll(`[data-split-group="${rowIndex}"]`).forEach(el => el.remove());

  const row = document.getElementById(`preview-row-${rowIndex}`);
  if (!row) return;

  const state = _splitState[rowIndex] || {};

  // Restore excluded checkbox
  const checkbox = row.querySelector('[name="excluded_rows"]');
  if (checkbox) checkbox.checked = state.wasDuplicate || false;

  // Restore row appearance
  row.classList.remove('opacity-60', 'bg-gray-50');
  if (state.wasDuplicate) row.classList.add('bg-amber-50');

  // Restore status and action cells
  const statusCell = document.getElementById(`status-cell-${rowIndex}`);
  if (statusCell && state.originalStatusHTML !== undefined) {
    statusCell.innerHTML = state.originalStatusHTML;
  }
  const actionCell = document.getElementById(`action-cell-${rowIndex}`);
  if (actionCell && state.originalActionHTML !== undefined) {
    actionCell.innerHTML = state.originalActionHTML;
  }

  if (typeof lucide !== 'undefined') lucide.createIcons();

  delete _splitState[rowIndex];
}
