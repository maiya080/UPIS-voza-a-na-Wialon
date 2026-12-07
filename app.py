import csv
import queue
import threading
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import ttk, filedialog, messagebox
from engine import Wialon, read_plan, prepare, write_one, COLUMNS, FORMAT

ROOT = Path(__file__).resolve().parent


class Application:
    def __init__(self, root):
        self.root = root
        self.api = Wialon()
        self.events = queue.Queue()
        self.busy = False
        self.plan = []
        self.ready = False
        self.path = None
        self.resources = []
        root.title('Almaks · Dodela vozača')
        root.geometry('1080x650')
        root.minsize(760, 480)
        style = ttk.Style(root)
        style.theme_use('clam')
        style.configure('.', background='#14243a', foreground='#f3f6fc', font=('Segoe UI',10))
        style.configure('TButton', padding=6)
        style.map('TButton', background=[('active','#304a68')], foreground=[('disabled','#aab5c3')])
        style.configure('TEntry', fieldbackground='#fff', foreground='#15243a')
        style.configure('Treeview', fieldbackground='#f5f7fa',background='#f5f7fa',foreground='#11233a',rowheight=27)
        style.configure('Treeview.Heading',background='#263e5a',foreground='white')
        root.configure(bg='#14243a')
        frame = ttk.Frame(root, padding=14)
        frame.pack(fill='both',expand=True)
        title = ttk.Frame(frame)
        title.pack(fill='x')
        self.logo = tk.PhotoImage(file=str(ROOT/'almaks.png'))
        ttk.Label(title,image=self.logo).pack(side='left',padx=(0,18))
        ttk.Label(title,text='Dodela vozača',font=('Segoe UI',20,'bold')).pack(side='left')
        self.token = tk.StringVar()
        self.zone = tk.StringVar(value='Europe/Belgrade')
        self.zone.trace_add('write', lambda *_: self.invalidate())
        self.controls = []
        bar = ttk.Frame(frame)
        bar.pack(fill='x',pady=10)
        ttk.Label(bar,text='API token').pack(side='left')
        self.entry = ttk.Entry(bar,textvariable=self.token,show='•',width=30)
        self.entry.pack(side='left',padx=5)
        self.controls.append(self.entry)
        self.login_button = self.button(bar,'Poveži se',self.login)
        self.logout_button = self.button(bar,'Odjava',self.logout)
        ttk.Label(bar,text='Zona rasporeda').pack(side='left',padx=(12,3))
        zone = ttk.Entry(bar,textvariable=self.zone,width=19)
        zone.pack(side='left')
        self.controls.append(zone)
        bar = ttk.Frame(frame)
        bar.pack(fill='x')
        self.button(bar,'Učitaj Excel',self.choose)
        self.button(bar,'Uputstvo i AI prompt',self.help)
        self.check_button = self.button(bar,'Proveri plan',self.check)
        self.write_button = self.button(bar,'Upiši spremne',self.write)
        self.save_button = self.button(bar,'Izvezi pregled',self.export)
        area = ttk.Frame(frame)
        area.pack(fill='both',expand=True,pady=12)
        columns = ('Red', *COLUMNS, 'Status')
        self.table = ttk.Treeview(area,columns=columns,show='headings',selectmode='browse')
        for name, width in zip(columns,(45,145,150,160,160,270)):
            self.table.heading(name,text=name)
            self.table.column(name,width=width,minwidth=40)
        sc = ttk.Scrollbar(area,command=self.table.yview)
        hor = ttk.Scrollbar(area,orient='horizontal',command=self.table.xview)
        self.table.configure(yscrollcommand=sc.set,xscrollcommand=hor.set)
        area.rowconfigure(0,weight=1)
        area.columnconfigure(0,weight=1)
        self.table.grid(row=0,column=0,sticky='nsew')
        sc.grid(row=0,column=1,sticky='ns')
        hor.grid(row=1,column=0,sticky='ew')
        self.info = tk.StringVar(value='Učitaj XLSX sa završenim intervalima. Za proveru istorije poveži nalog.')
        ttk.Label(frame,textvariable=self.info,wraplength=940).pack(anchor='w')
        root.protocol('WM_DELETE_WINDOW', self.close)
        root.after(100,self.poll)
        self.buttons()

    def button(self, parent, name, fn):
        btn = ttk.Button(parent,text=name,command=fn)
        btn.pack(side='left',padx=(0,5))
        self.controls.append(btn)
        return btn

    def buttons(self):
        for widget in self.controls:
            widget.configure(state='disabled' if self.busy else 'normal')
        if self.busy:
            return
        for button, ok in ((self.entry,not self.api.sid),(self.login_button,not self.api.sid),
                           (self.logout_button,self.api.sid),(self.check_button,self.path and self.api.sid),
                           (self.write_button,self.ready),(self.save_button,self.plan)):
            button.configure(state='normal' if ok else 'disabled')

    def run(self, message, task, done):
        if self.busy:
            return
        self.busy = True
        self.buttons()
        self.info.set(message)
        def worker():
            try:
                self.events.put(('done',done,task()))
            except Exception as exc:
                self.events.put(('error',None,str(exc)))
        threading.Thread(target=worker,daemon=True).start()

    def poll(self):
        try:
            while True:
                kind,callback,data = self.events.get_nowait()
                if kind == 'row':
                    self.plan[data[0]]['status'] = data[1]
                    self.show_row(data[0])
                    self.info.set(f'Obrada reda {self.plan[data[0]]["number"]}: {data[1]}')
                    continue
                self.busy = False
                if kind == 'error':
                    self.ready = False
                    self.info.set(data)
                    messagebox.showerror('Obrada zaustavljena',data)
                else:
                    callback(data)
                self.buttons()
        except queue.Empty:
            pass
        if self.root.winfo_exists():
            self.root.after(100,self.poll)

    def invalidate(self):
        self.ready = False
        self.plan = []
        if hasattr(self,'table'):
            self.table.delete(*self.table.get_children())
            self.info.set('Ponovo proveri fajl za izabranu zonu.')
            self.buttons()

    def login(self):
        token = self.token.get().strip()
        if not token:
            return messagebox.showinfo('Prijava','Unesi token u polje API token.')
        self.token.set('')
        self.run('Povezivanje…', lambda:self.api.login(token),
                 lambda _:self.info.set('Nalog je povezan. Možeš da proveriš plan.'))

    def logout(self):
        self.invalidate()
        self.run('Odjava…',self.api.logout,lambda _: self.info.set('Sesija je zatvorena.'))

    def close(self):
        if self.busy:
            return messagebox.showinfo('Obrada traje','Sačekaj završetak tekuće operacije.')
        if self.api.sid:
            try:
                self.api.logout()
            except Exception:
                messagebox.showwarning('Odjava','Server nije potvrdio odjavu. Lokalna sesija je zatvorena.')
        self.root.destroy()

    def choose(self):
        path = filedialog.askopenfilename(filetypes=[('Excel raspored','*.xlsx')])
        if path:
            self.invalidate()
            self.path = path
            zone = self.zone.get().strip()
            self.run('Čitam prvi list…',lambda:read_plan(path,zone),self.display)

    def display(self, plan):
        self.plan = plan
        self.table.delete(*self.table.get_children())
        for i in range(len(plan)):
            self.show_row(i)
        count = sum(r['status']=='Spremno' for r in plan)
        self.ready = bool(count)
        self.info.set(f'{Path(self.path).name} · Redova: {len(plan)} · Spremno za upis: {count}')

    def show_row(self,i):
        row = self.plan[i]
        vals = [row[k] for k in ('number','unit','driver','start','end','status')]
        vals = [v.strftime(FORMAT) if isinstance(v,datetime) else str(v or '') for v in vals]
        if self.table.exists(str(i)):
            self.table.item(str(i),values=vals)
        else:
            self.table.insert('','end',iid=str(i),values=vals)

    def check(self):
        path, zone = self.path,self.zone.get().strip()
        self.invalidate()
        def task():
            plan = read_plan(path,zone)
            catalog = self.api.catalog()
            end = max((r['b'] for r in plan if r['status']=='Učitan'),default=0)
            history = self.api.history(catalog[2],end) if end else {}
            prepare(plan,catalog,history)
            return plan,catalog[2]
        def done(result):
            plan,self.resources = result
            self.display(plan)
        self.run('Čitam vozila, vozače i istoriju…',task,done)

    def write(self):
        jobs = [(i,r.copy()) for i,r in enumerate(self.plan) if r['status']=='Spremno']
        if not jobs or not messagebox.askyesno('Potvrda upisa',f'Upisati {len(jobs)} intervala na povezani Wialon nalog? Zona: {self.zone.get()}'):
            return
        self.ready = False
        def task():
            units,drivers,resources = self.api.catalog()
            for i,row in jobs:
                try:
                    if units.get(row['unit']) != [row['uid']] or drivers.get(row['driver']) != [row['key']] or set(resources)!=set(self.resources):
                        raise ValueError('Promenjeni su dostupni objekti ili resursi.')
                    status = write_one(self.api,row,resources)
                except Exception as exc:
                    self.events.put(('row',None,(i,'Za proveru — '+str(exc))))
                    raise RuntimeError(f"Red {row['number']}. {exc} Proveri istoriju pre ponavljanja. Moguć je delimičan upis. Preostali redovi nisu obrađeni.") from exc
                self.events.put(('row',None,(i,status)))
        self.run('Proveravam stanje pre upisa…',task,lambda _:self.info.set('Obrada završena. Status svakog reda prikazan je u tabeli.'))

    def export(self):
        path = filedialog.asksaveasfilename(defaultextension='.csv',initialfile='Pregled_dodela.csv')
        if not path:
            return
        try:
            with open(path,'w',encoding='utf-8-sig',newline='') as fp:
                writer = csv.writer(fp,delimiter=';')
                writer.writerow(('Red',*COLUMNS,'Status'))
                for item in self.table.get_children():
                    values = self.table.item(item,'values')
                    writer.writerow(["'"+v if v.lstrip().startswith(('=','+','-','@')) else v for v in values])
        except OSError as exc:
            messagebox.showerror('Izvoz',str(exc))

    def help(self):
        win = tk.Toplevel(self.root)
        win.title('Priprema Excela i podešavanje naloga')
        win.geometry('730x570')
        info = ('Prvi list · Jedan red po dodeli · Nazivi kolona:\n'+' | '.join(COLUMNS)+
                '\nPrimer: BG TEST-01 | Ana Primer | 07.12.2026 08:00:00 | 07.12.2026 16:00:00\n\n'
                'Nalog: pregled vozila, pregled i uređivanje vozača na resursu, pravo za zahtevanje izveštaja i poruka. '
                'Učitaj resurse sa svim relevantnim vozačima. Unesi token tog korisnika.\n'
                'Zona rasporeda određuje konverziju za API. Za lokalno vreme u Srbiji koristi Europe/Belgrade. '
                'Za isti prikaz u Wialonu podesi odgovarajuću zonu korisnika i letnje vreme. Format prikaza je proizvoljan.')
        ttk.Label(win,text=info,wraplength=670,padding=12).pack(fill='x')
        prompt = (ROOT/'prompt.txt').read_text(encoding='utf-8').strip()
        box = tk.Text(win,wrap='word',padx=12,pady=10,height=13)
        box.insert('1.0',prompt)
        box.configure(state='disabled')
        box.pack(fill='both',expand=True)
        btn = ttk.Button(win,text='Kopiraj AI prompt')
        def copy():
            win.clipboard_clear()
            win.clipboard_append(prompt)
            btn.configure(text='Prompt je kopiran')
        btn.configure(command=copy)
        btn.pack(pady=8)


if __name__ == '__main__':
    window = tk.Tk()
    Application(window)
    window.mainloop()
