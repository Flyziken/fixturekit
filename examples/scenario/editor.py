"""Experimental source-only FixtureKit Studio scenario editor."""
import argparse
from copy import deepcopy
import json
from pathlib import Path

from iot_fixturekit import FixtureError
from iot_fixturekit.cli import read_json
from examples.scenario.offline_regression import (
    MAX_STEPS, load_manifest, manifest_device, run_document,
)


def make_step(device, response, value, expected, expected_value, advance):
    """Translate structured editor fields; validation uses the actual runner."""
    if device not in ('climate', 'switch'):
        raise FixtureError('unsupported device')
    if response not in ('200', '503'):
        raise FixtureError('unsupported response')
    frame = {'status': int(response)}
    state = {'status': expected}
    if response == '200':
        if device == 'climate':
            frame['temperature'] = json.loads(value)
        else:
            frame['relay_state'] = int(value)
    if device == 'climate' and expected == 'available':
        state['temperature'] = json.loads(expected_value)
    step = {'response': frame, 'expected': state}
    if advance.strip():
        step['advance_ms'] = int(advance)
    load_manifest({'schema_version': 1, 'device': device, 'steps': [step]})
    return step


class Editor:
    def __init__(self, device='climate'):
        self.device = device
        self.steps = []

    def document(self):
        return {'schema_version': 1, 'device': self.device, 'steps': deepcopy(self.steps)}

    def replace(self, document):
        device = manifest_device(document)
        load_manifest(document)
        self.device = device
        self.steps = deepcopy(document['steps'])

    def change(self, index, step):
        candidate = self.document()
        if index is None:
            candidate['steps'].append(step)
        else:
            candidate['steps'][index] = step
        self.replace(candidate)

    def remove(self, index):
        del self.steps[index]

    def move(self, index, delta):
        target = index + delta
        if not 0 <= index < len(self.steps) or not 0 <= target < len(self.steps):
            return index
        self.steps[index], self.steps[target] = self.steps[target], self.steps[index]
        return target

    def save(self, path):
        document = self.document()
        load_manifest(document)
        with Path(path).open('x', encoding='utf-8') as stream:
            json.dump(document, stream, indent=2, allow_nan=False)
            stream.write('\n')

    def run(self):
        return run_document(self.document())

    def diagnose(self):
        from examples.scenario.step_diagnostics import diagnose_unified
        return diagnose_unified(self.document(), scenario=f"editor-{self.device}")


def build_window(root, tk, ttk, dialogs, messages):
    root.title('FixtureKit Studio | Scenario editor (experimental)')
    root.geometry('850x610')
    root.minsize(650, 500)
    model = Editor()
    saved_document = json.dumps(model.document(), sort_keys=True)
    frame = ttk.Frame(root, padding=16)
    frame.pack(fill='both', expand=True)
    frame.columnconfigure(0, weight=1)
    frame.rowconfigure(3, weight=1)
    ttk.Label(frame, text='Scenario editor', font=('TkDefaultFont', 18, 'bold')).grid(row=0, sticky='w')
    ttk.Label(frame, text='Reviewed synthetic data only. No hardware or network transport.').grid(row=1, sticky='w', pady=(0, 8))
    top = ttk.Frame(frame)
    top.grid(row=2, sticky='ew', pady=4)
    device = tk.StringVar(value='climate')
    ttk.Label(top, text='Device').pack(side='left')
    selector = ttk.Combobox(top, textvariable=device, values=('climate', 'switch'), state='readonly', width=12)
    selector.pack(side='left', padx=8)
    tree = ttk.Treeview(frame, columns=('time', 'response', 'expected'), show='headings', selectmode='browse', height=8)
    for col, label in [('time', 'Advance (ms)'), ('response', 'Response'), ('expected', 'Expected state')]:
        tree.heading(col, text=label)
        tree.column(col, width=150 if col == 'time' else 240)
    tree.grid(row=3, sticky='nsew', pady=8)
    scroll = ttk.Scrollbar(frame, orient='vertical', command=tree.yview)
    scroll.grid(row=3, column=1, sticky='ns', pady=8)
    tree.configure(yscrollcommand=scroll.set)
    fields = ttk.Frame(frame)
    fields.grid(row=4, sticky='ew')
    response = tk.StringVar(value='200')
    value = tk.StringVar(value='20')
    expected = tk.StringVar(value='available')
    expected_value = tk.StringVar(value='20')
    advance = tk.StringVar(value='0')
    status = tk.StringVar(value='Add a step, or open a reviewed manifest.')
    draft_status = tk.StringVar()
    variables = (response, value, expected, expected_value, advance)
    clean_fields = tuple(v.get() for v in variables)
    form_index = None
    for i, (label, variable) in enumerate([('HTTP status', response), ('Response value', value), ('Expected status', expected), ('Expected temp.', expected_value), ('Advance (ms)', advance)]):
        ttk.Label(fields, text=label).grid(row=0, column=i, sticky='w', padx=3)
        if i in (0, 2):
            control = ttk.Combobox(fields, textvariable=variable, values=('200', '503') if i == 0 else ('available', 'unavailable'), state='readonly', width=12)
            if i == 2:
                state_selector = control
        else:
            control = ttk.Entry(fields, textvariable=variable, width=12)
        control.grid(row=1, column=i, sticky='ew', padx=3)
        fields.columnconfigure(i, weight=1)
    actions = ttk.Frame(frame)
    actions.grid(row=5, sticky='ew', pady=8)
    report = tk.Text(frame, height=5, wrap='word', state='disabled')
    report.grid(row=6, sticky='ew')
    ttk.Label(frame, textvariable=status, wraplength=600).grid(row=7, sticky='w', pady=6)
    ttk.Label(frame, textvariable=draft_status, wraplength=600).grid(row=8, sticky='w')

    def selected():
        items = tree.selection()
        return int(items[0]) if items else None

    def show(result):
        report.configure(state='normal')
        report.delete('1.0', 'end')
        report.insert('1.0', json.dumps(result, indent=2, sort_keys=True))
        report.configure(state='disabled')

    def dirty():
        return tuple(v.get() for v in variables) != clean_fields

    def unsaved():
        # JSON preserves numeric representation (20 versus 20.0).
        return json.dumps(model.document(), sort_keys=True) != saved_document

    def mark_fields(*args):
        fields_message = ('Unapplied fields: Add, Update or Reset fields before Run/Save.'
                          if dirty() else 'Fields match the current step.')
        draft_status.set(fields_message + (' Unsaved scenario changes.' if unsaved() else ''))
        if dirty():
            show({})
            status.set('Result cleared. Apply or reset fields, then run again.')

    def reset_fields():
        nonlocal clean_fields, form_index
        form_index = selected()
        if form_index is None:
            values = ('200', '20' if model.device == 'climate' else '0',
                      'available' if model.device == 'climate' else 'off', '20', '0')
        else:
            step = model.steps[form_index]
            r, e = step['response'], step['expected']
            values = (str(r['status']), str(r.get('temperature', r.get('relay_state', ''))),
                      e['status'], str(e.get('temperature', '')), str(step.get('advance_ms', '')))
        for variable, value_text in zip(variables, values):
            variable.set(value_text)
        clean_fields = tuple(v.get() for v in variables)
        mark_fields()

    def require_applied():
        if dirty():
            raise FixtureError('unapplied form fields')

    def refresh(index=None):
        device.set(model.device)
        selector.configure(state='disabled' if model.steps else 'readonly')
        state_selector.configure(values=('available', 'unavailable') if model.device == 'climate' else ('off', 'on', 'unavailable'))
        tree.delete(*tree.get_children())
        for i, step in enumerate(model.steps):
            tree.insert('', 'end', iid=str(i), values=(step.get('advance_ms', 0), json.dumps(step['response']), json.dumps(step['expected'])))
        if index is not None and 0 <= index < len(model.steps):
            tree.selection_set(str(index))
            tree.see(str(index))
        reset_fields()
        status.set(f'{len(model.steps)}/{MAX_STEPS} steps. Run to compare independent expectations.')
        show({})

    def pick(event=None):
        index = selected()
        if index == form_index:
            return
        if dirty() and not messages.askyesno('Discard fields', 'Discard unapplied fields?', parent=root):
            if form_index is None:
                tree.selection_remove(*tree.selection())
            else:
                tree.selection_set(str(form_index))
            return
        reset_fields()

    def set_device(event=None):
        if not model.steps:
            if dirty() and not messages.askyesno('Change device', 'Discard unapplied fields?', parent=root):
                device.set(model.device)
                return
            model.device = device.get()
            refresh()

    def guarded(action):
        try:
            action()
        except (FixtureError, ValueError, OSError, TypeError, KeyError, IndexError, RecursionError):
            show({})
            status.set('Operation rejected. Check fields, limits and output location.')
            messages.showerror('Scenario editor', status.get(), parent=root)

    def edit(index):
        step = make_step(model.device, response.get(), value.get(), expected.get(), expected_value.get(), advance.get())
        model.change(index, step)
        refresh(len(model.steps)-1 if index is None else index)

    def update():
        index = selected()
        if index is None:
            raise ValueError('select a step')
        edit(index)

    def remove():
        require_applied()
        index = selected()
        if index is not None:
            model.remove(index)
            refresh(min(index, len(model.steps)-1))

    def move(delta):
        require_applied()
        index = selected()
        if index is not None:
            refresh(model.move(index, delta))

    def confirm_discard(title):
        return not (dirty() or unsaved()) or messages.askyesno(
            title, 'Discard unsaved scenario changes and unapplied fields?', parent=root)

    def new_file():
        nonlocal saved_document
        if confirm_discard('New scenario'):
            model.steps.clear()
            saved_document = json.dumps(model.document(), sort_keys=True)
            refresh()

    def open_file():
        nonlocal saved_document
        path = dialogs.askopenfilename(parent=root, filetypes=[('JSON manifest', '*.json')])
        if path and confirm_discard('Replace scenario'):
            model.replace(read_json(Path(path)))
            saved_document = json.dumps(model.document(), sort_keys=True)
            refresh(0)

    def save_file():
        nonlocal saved_document
        require_applied()
        path = dialogs.asksaveasfilename(parent=root, defaultextension='.json', filetypes=[('New JSON manifest', '*.json')])
        if path:
            model.save(path)
            saved_document = json.dumps(model.document(), sort_keys=True)
            mark_fields()
            status.set('Saved new manifest. Existing files are never overwritten.')

    def run():
        require_applied()
        result = model.run()
        show(result)
        status.set('Regression result: ' + result['status'])

    def close_window():
        if confirm_discard('Close editor'):
            root.destroy()

    root.protocol('WM_DELETE_WINDOW', close_window)
    selector.bind('<<ComboboxSelected>>', set_device)
    tree.bind('<<TreeviewSelect>>', pick)
    for parent, label, callback in [(top, 'New', new_file), (top, 'Open…', open_file), (top, 'Save new…', save_file), (top, 'Run', run), (actions, 'Add', lambda: edit(None)), (actions, 'Update', update), (actions, 'Remove', remove), (actions, 'Move up', lambda: move(-1)), (actions, 'Move down', lambda: move(1)), (actions, 'Reset fields', reset_fields)]:
        ttk.Button(parent, text=label, command=lambda cb=callback: guarded(cb)).pack(side='left', padx=3)
    for variable in variables:
        variable.trace_add('write', mark_fields)
    refresh()
    return model


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args(argv)
    try:
        import tkinter as tk
        from tkinter import ttk, filedialog, messagebox
        root = tk.Tk()
    except (ImportError, RuntimeError):
        print('Tk graphical environment required.')
        return 2
    except Exception as exc:
        if type(exc).__name__ != 'TclError':
            raise
        print('Tk graphical environment required.')
        return 2
    build_window(root, tk, ttk, filedialog, messagebox)
    root.mainloop()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
