import os,secrets,string
from datetime import datetime,timezone
from flask import Flask,request,redirect,url_for,render_template_string,flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager,UserMixin,login_user,logout_user,login_required
from werkzeug.security import generate_password_hash,check_password_hash

app=Flask(__name__)
app.config["SECRET_KEY"]=os.environ.get("SECRET_KEY") or secrets.token_hex(32)
url=os.getenv("DATABASE_URL","sqlite:///dolphin.db")
if url.startswith("postgres://"): url=url.replace("postgres://","postgresql+psycopg://",1)
elif url.startswith("postgresql://"): url=url.replace("postgresql://","postgresql+psycopg://",1)
app.config.update(SQLALCHEMY_DATABASE_URI=url,SQLALCHEMY_TRACK_MODIFICATIONS=False)
db=SQLAlchemy(app); lm=LoginManager(app); lm.login_view="login"
class Admin(UserMixin):
 id="admin"
 def verify(self,p): return bool(os.getenv("ADMIN_PASSWORD")) and check_password_hash(generate_password_hash(os.getenv("ADMIN_PASSWORD")),p)
@lm.user_loader
def load(uid): return Admin() if uid=="admin" and os.getenv("ADMIN_PASSWORD") else None
class Shipment(db.Model):
 id=db.Column(db.Integer,primary_key=True); code=db.Column(db.String(20),unique=True,index=True,nullable=False)
 sender=db.Column(db.String(120),nullable=False); recipient=db.Column(db.String(120),nullable=False)
 origin=db.Column(db.String(160),nullable=False); destination=db.Column(db.String(160),nullable=False)
 description=db.Column(db.String(240),default=""); fee=db.Column(db.String(40),default="")
 status=db.Column(db.String(80),default="Shipment received"); created=db.Column(db.DateTime,default=lambda:datetime.now(timezone.utc))
 events=db.relationship("Event",backref="shipment",cascade="all,delete-orphan",order_by="Event.created")
class Event(db.Model):
 id=db.Column(db.Integer,primary_key=True); shipment_id=db.Column(db.Integer,db.ForeignKey("shipment.id"),nullable=False)
 status=db.Column(db.String(80),nullable=False); note=db.Column(db.String(240),default="")
 created=db.Column(db.DateTime,default=lambda:datetime.now(timezone.utc))
def newcode():
 while True:
  c="DOL"+"".join(secrets.choice(string.ascii_uppercase+string.digits) for _ in range(10))
  if not Shipment.query.filter_by(code=c).first(): return c
BASE="""<!doctype html><html><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>{{title}} | Dolphin Delivery</title><style>
*{box-sizing:border-box}body{margin:0;background:#f1f8fa;color:#193747;font:16px Arial}header{background:linear-gradient(120deg,#06334b,#0785ad);color:white;padding:16px 5%;display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap}.brand{font-size:22px;font-weight:bold;color:white;text-decoration:none}.nav a{color:white;margin-left:14px;text-decoration:none}main{max-width:950px;margin:32px auto;padding:0 16px}.panel,.card{background:white;padding:26px;border-radius:16px;margin:14px 0;box-shadow:0 5px 20px #06334b12}h1{color:#073b55}input,textarea,select{width:100%;padding:12px;margin:6px 0 14px;border:1px solid #c8dce2;border-radius:8px;font:inherit}button,.btn{background:#087eaa;color:white;border:0;border-radius:8px;padding:12px 17px;text-decoration:none;cursor:pointer;display:inline-block}.pill{background:#d9f4f1;color:#075b62;padding:7px 12px;border-radius:20px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px}.event{border-left:3px solid #18a4b4;padding:8px 14px;margin:10px 0}table{width:100%;border-collapse:collapse}td,th{text-align:left;padding:10px;border-bottom:1px solid #e3edef}footer{text-align:center;padding:25px;color:#718894}.flash{background:#fff0d6;padding:12px;border-radius:8px}@media print{header,footer,.no-print{display:none}.panel{box-shadow:none}}</style></head><body><header><a class=brand href='/'>🐬 DOLPHIN DELIVERY</a><nav class=nav><a href='/'>Home</a><a href='/track'>Track</a>{% if current_user.is_authenticated %}<a href='/admin'>Dashboard</a><a href='/logout'>Logout</a>{% else %}<a href='/login'>Admin</a>{% endif %}</nav></header><main>{% for m in get_flashed_messages() %}<p class=flash>{{m}}</p>{% endfor %}{{body|safe}}</main><footer>Dolphin Delivery · <a href='mailto:gabrielacamila6020@gmail.com'>gabrielacamila6020@gmail.com</a></footer></body></html>"""
def page(title,body,**kw): return render_template_string(BASE,title=title,body=render_template_string(body,**kw),**kw)
@app.route("/")
def home(): return page("Home","""<section class=panel><p>YOUR PARCEL. OUR PROMISE.</p><h1>Every delivery has a story. Track yours.</h1><p>Dependable shipment coordination with clear tracking updates.</p><form action=/track><label>Tracking code</label><input name=code placeholder='DOLXXXXXXXXXX' required><button>Track shipment</button></form></section><div class=grid><div class=card><h3>Shipment updates</h3>Follow your parcel's progress.</div><div class=card><h3>Printable receipts</h3>Keep a record of each shipment.</div></div>""")
@app.route("/track")
def track():
 c=request.args.get("code","").strip().upper()
 if not c: return page("Track","<section class=panel><h1>Track shipment</h1><form><input name=code required placeholder='Enter tracking code'><button>Search</button></form></section>")
 s=Shipment.query.filter_by(code=c).first()
 if not s: return page("Not found","<section class=panel><h1>Tracking code not found</h1><a href=/track>Try again</a></section>"),404
 return page("Tracking","""<section class=panel><small>TRACKING NUMBER</small><h1>{{s.code}}</h1><span class=pill>{{s.status}}</span><div class=grid><p><b>Origin</b><br>{{s.origin}}</p><p><b>Destination</b><br>{{s.destination}}</p><p><b>Recipient</b><br>{{s.recipient}}</p></div><h3>Shipment history</h3>{% for e in s.events %}<div class=event><b>{{e.status}}</b><br><small>{{e.created.strftime('%d %b %Y %H:%M UTC')}}</small><p>{{e.note}}</p></div>{% endfor %}<a class='btn no-print' href='/receipt/{{s.code}}'>Receipt</a></section>""",s=s)
@app.route("/receipt/<c>")
def receipt(c):
 s=Shipment.query.filter_by(code=c.upper()).first_or_404()
 return page("Receipt","""<section class=panel><p>DOLPHIN DELIVERY · SHIPMENT RECEIPT</p><h1>Receipt</h1><h2>{{s.code}}</h2><table>{% for k,v in [('Sender',s.sender),('Recipient',s.recipient),('Origin',s.origin),('Destination',s.destination),('Package',s.description),('Fee',s.fee or 'To be confirmed'),('Status',s.status)] %}<tr><th>{{k}}</th><td>{{v}}</td></tr>{% endfor %}</table><button class=no-print onclick='window.print()'>Print receipt</button></section>""",s=s)
@app.route("/login",methods=["GET","POST"])
def login():
 if request.method=="POST":
  a=Admin()
  if request.form.get("username")==os.getenv("ADMIN_USERNAME","admin") and a.verify(request.form.get("password","")): login_user(a); return redirect("/admin")
  flash("Login failed. Check credentials and server configuration.")
 return page("Admin login","<section class=panel><h1>Admin sign in</h1><form method=post><label>Username</label><input name=username required><label>Password</label><input name=password type=password required><button>Sign in</button></form></section>")
@app.route("/logout")
@login_required
def logout(): logout_user(); return redirect("/")
@app.route("/admin")
@login_required
def admin():
 rows=Shipment.query.order_by(Shipment.created.desc()).all()
 return page("Dashboard","""<section class=panel><h1>Operations dashboard</h1><a class=btn href=/admin/new>Create shipment</a>{% for s in rows %}<div class=card><b>{{s.code}}</b> · {{s.recipient}} · <span class=pill>{{s.status}}</span><p>{{s.origin}} → {{s.destination}}</p><a href='/receipt/{{s.code}}'>Receipt</a> · <a href='/admin/update/{{s.id}}'>Update status</a></div>{% else %}<p>No shipments created yet.</p>{% endfor %}</section>""",rows=rows)
@app.route("/admin/new",methods=["GET","POST"])
@login_required
def create():
 if request.method=="POST":
  f={k:request.form.get(k,"").strip() for k in ["sender","recipient","origin","destination","description","fee"]}
  if all(f[k] for k in ["sender","recipient","origin","destination"]):
   s=Shipment(**f,code=newcode()); db.session.add(s); db.session.flush(); db.session.add(Event(shipment_id=s.id,status=s.status,note="Shipment registered.")); db.session.commit(); return redirect("/receipt/"+s.code)
  flash("Complete all required fields.")
 return page("New shipment","""<section class=panel><h1>Create shipment</h1><form method=post><div class=grid>{% for k in ['sender','recipient','origin','destination','description','fee'] %}<div><label>{{k|capitalize}}</label><input name={{k}} {% if k in ['sender','recipient','origin','destination'] %}required{% endif %}></div>{% endfor %}</div><button>Create shipment and receipt</button></form></section>""")
@app.route("/admin/update/<int:sid>",methods=["GET","POST"])
@login_required
def update(sid):
 s=Shipment.query.get_or_404(sid)
 if request.method=="POST":
  st=request.form.get("status","").strip(); note=request.form.get("note","").strip()
  if st: s.status=st; db.session.add(Event(shipment_id=s.id,status=st,note=note)); db.session.commit(); return redirect("/admin")
 return page("Update status","""<section class=panel><h1>Update {{s.code}}</h1><form method=post><label>Status</label><select name=status>{% for x in ['Shipment received','Processing','In transit','Arrived at destination facility','Out for delivery','Delivered','Delivery exception'] %}<option>{{x}}</option>{% endfor %}</select><label>Note</label><textarea name=note></textarea><button>Save update</button></form></section>""",s=s)
with app.app_context(): db.create_all()
if __name__=="__main__": app.run(host="0.0.0.0",port=int(os.getenv("PORT",5000)))
