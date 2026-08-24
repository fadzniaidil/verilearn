import { useState, type FormEvent } from 'react'
import type { UserRole } from '../api/auth'
import type { NavigationItem, NavigationItemInput } from '../api/navigation'
import { PageHeader } from '../components/PageHeader'

const roles: UserRole[] = ['student', 'supervisor', 'admin', 'examiner', 'programme_coordinator']
const emptyForm: NavigationItemInput = {
  label: '', route: '/', page_key: 'dashboard', icon: 'circle', permission: null,
  allowed_roles: ['admin'], sort_order: 100, is_active: true,
}

type Props = {
  items: NavigationItem[]
  isLoading: boolean
  onSave: (payload: NavigationItemInput, id?: string) => Promise<void>
  onRefresh: () => Promise<void>
}

export function MenuManagementPage({ items, isLoading, onSave, onRefresh }: Props) {
  const [form, setForm] = useState<NavigationItemInput>(emptyForm)
  const [editingId, setEditingId] = useState<string | undefined>()

  async function submit(event: FormEvent) {
    event.preventDefault()
    await onSave(form, editingId)
    setForm(emptyForm)
    setEditingId(undefined)
  }

  function edit(item: NavigationItem) {
    const { id, created_at, updated_at, ...payload } = item
    void id; void created_at; void updated_at
    setForm(payload)
    setEditingId(item.id)
  }

  return <>
    <PageHeader eyebrow="System configuration" title="Menu management" copy="Navigation labels, URL paths, role visibility, order, and active status are stored in PostgreSQL." />
    <div className="menu-management-grid">
      <section className="card">
        <div className="card-header card-heading"><h2 className="h5">Database menu items</h2><button className="btn btn-outline-dark btn-sm" onClick={() => void onRefresh()} disabled={isLoading}>Refresh</button></div>
        <div className="card-body menu-table-wrap">
          <table className="menu-table"><thead><tr><th>Label / route</th><th>Roles</th><th>Order</th><th>Status</th><th /></tr></thead>
            <tbody>{items.map((item) => <tr key={item.id}><td><strong>{item.label}</strong><code>{item.route}</code></td><td>{item.allowed_roles.join(', ')}</td><td>{item.sort_order}</td><td><span className={`badge ${item.is_active ? 'bg-success' : 'bg-secondary'}`}>{item.is_active ? 'Active' : 'Hidden'}</span></td><td><button className="btn btn-outline-dark btn-sm" onClick={() => edit(item)}>Edit</button></td></tr>)}</tbody>
          </table>
          {!isLoading && items.length === 0 && <p className="text-secondary">No menu records found.</p>}
        </div>
      </section>
      <section className="card"><div className="card-header"><h2 className="h5">{editingId ? 'Edit menu item' : 'Add menu item'}</h2></div>
        <form className="card-body menu-form" onSubmit={submit}>
          <label className="form-label">Label<input className="form-control" value={form.label} onChange={(e) => setForm({...form, label:e.target.value})} required /></label>
          <label className="form-label">URL route<input className="form-control" value={form.route} onChange={(e) => setForm({...form, route:e.target.value})} pattern="/[a-z0-9][a-z0-9/-]*" required /></label>
          <label className="form-label">Page key<select className="form-select" value={form.page_key} onChange={(e) => setForm({...form, page_key:e.target.value})}>{['dashboard','student','supervisor','admin','menu-management','examiner','coordinator','research-papers'].map((key) => <option key={key}>{key}</option>)}</select></label>
          <label className="form-label">Permission<input className="form-control" value={form.permission ?? ''} onChange={(e) => setForm({...form, permission:e.target.value || null})} placeholder="dashboard:view" /></label>
          <div><span className="form-label">Visible to roles</span><div className="role-checkboxes">{roles.map((role) => <label key={role}><input type="checkbox" checked={form.allowed_roles.includes(role)} onChange={(e) => setForm({...form, allowed_roles:e.target.checked ? [...form.allowed_roles, role] : form.allowed_roles.filter((value) => value !== role)})} /> {role.replaceAll('_',' ')}</label>)}</div></div>
          <label className="form-label">Sort order<input className="form-control" type="number" min="0" value={form.sort_order} onChange={(e) => setForm({...form, sort_order:Number(e.target.value)})} /></label>
          <label className="menu-active"><input type="checkbox" checked={form.is_active} onChange={(e) => setForm({...form, is_active:e.target.checked})} /> Active</label>
          <div className="d-flex gap-2"><button className="btn btn-primary" disabled={form.allowed_roles.length === 0}>Save menu item</button>{editingId && <button className="btn btn-outline-dark" type="button" onClick={() => {setForm(emptyForm);setEditingId(undefined)}}>Cancel</button>}</div>
        </form>
      </section>
    </div>
  </>
}
