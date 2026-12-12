import os,secrets,string
from datetime import datetime,timezone
from flask import Flask,request,redirect,url_for,render_template_string,flash,jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager,UserMixin,login_user,logout_user,login_required
from werkzeug.security import generate_password_hash,check_password_hash
from sqlalchemy import text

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
BASE="""<!doctype html><html><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><meta name=description content='{{description|default("Dolphin Delivery online parcel tracking. Enter your tracking number to view recorded shipment updates and delivery progress.")}}'><meta name=robots content='{{robots|default("index,follow")}}'><link rel=canonical href='{{request.url_root.rstrip("/")}}{{request.path}}'><meta property=og:type content=website><meta property=og:site_name content='Dolphin Delivery'><meta property=og:title content='{{title}} | Dolphin Delivery'><meta property=og:description content='{{description|default("Dolphin Delivery online parcel tracking and shipment updates.")}}'><meta property=og:url content='{{request.url_root.rstrip("/")}}{{request.path}}'><title>{{title}} | Dolphin Delivery</title><script type='application/ld+json'>{"@context":"https://schema.org","@type":"Organization","name":"Dolphin Delivery","url":"https://dolphin-delivery.onrender.com/","email":"gabrielacamila6020@gmail.com","description":"Online parcel tracking and shipment status updates."}</script><style>
*{box-sizing:border-box}body{margin:0;background:#f1f8fa;color:#193747;font:16px Arial}header{background:linear-gradient(120deg,#06334b,#0785ad);color:white;padding:16px 5%;display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap}.brand{font-size:22px;font-weight:bold;color:white;text-decoration:none}.nav a{color:white;margin-left:14px;text-decoration:none}main{max-width:950px;margin:32px auto;padding:0 16px}.panel,.card{background:white;padding:26px;border-radius:16px;margin:14px 0;box-shadow:0 5px 20px #06334b12}h1{color:#073b55}input,textarea,select{width:100%;padding:12px;margin:6px 0 14px;border:1px solid #c8dce2;border-radius:8px;font:inherit}button,.btn{background:#087eaa;color:white;border:0;border-radius:8px;padding:12px 17px;text-decoration:none;cursor:pointer;display:inline-block}.pill{background:#d9f4f1;color:#075b62;padding:7px 12px;border-radius:20px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px}.event{border-left:3px solid #18a4b4;padding:8px 14px;margin:10px 0}table{width:100%;border-collapse:collapse}td,th{text-align:left;padding:10px;border-bottom:1px solid #e3edef}footer{text-align:center;padding:25px;color:#718894}.flash{background:#fff0d6;padding:12px;border-radius:8px}.route-note{background:#eaf7fb;border:1px solid #b9e4ed;border-radius:14px;padding:16px;margin:18px 0}.route{display:grid;grid-template-columns:repeat(auto-fit,minmax(135px,1fr));gap:10px;margin:16px 0}.route-step{background:#f5fafb;border:1px solid #d9e9ed;border-radius:12px;padding:13px;min-height:105px}.route-step b{display:block;color:#075575;margin:7px 0}.route-step small{color:#587782}.route-dot{width:25px;height:25px;border-radius:50%;display:grid;place-items:center;background:#087eaa;color:white;font-weight:bold}
.receipt-wrap{max-width:760px;margin:22px auto;background:#fff;border:1px solid #dce9ed;border-radius:18px;overflow:hidden;box-shadow:0 14px 40px #073b5518}.receipt-top{background:linear-gradient(125deg,#052f49,#087fa5);color:#fff;padding:28px 32px;display:flex;justify-content:space-between;align-items:center;gap:18px}.receipt-brand{display:flex;align-items:center;gap:14px}.receipt-brand h1{color:#fff;margin:0;font-size:24px;letter-spacing:1px}.receipt-brand p{margin:5px 0 0;color:#d8f5fb;font-size:11px;letter-spacing:2px}.receipt-logo{width:76px;height:76px;flex:none}.receipt-label{text-align:right;font-size:11px;letter-spacing:2px;color:#d8f5fb}.receipt-label strong{display:block;color:white;font-size:23px;letter-spacing:0;margin-top:6px}.receipt-body{padding:28px 32px}.receipt-code{background:#eff8fa;border:1px dashed #8dbdc9;border-radius:12px;padding:16px 18px;margin-bottom:22px}.receipt-code small{color:#547482;letter-spacing:1.5px;font-weight:bold}.receipt-code strong{display:block;font-size:24px;letter-spacing:2px;color:#075575;margin-top:7px;overflow-wrap:anywhere}.receipt-section-title{font-size:12px;letter-spacing:1.5px;color:#087eaa;font-weight:bold;margin:24px 0 10px}.receipt-table th{width:34%;color:#607b87;font-weight:600;font-size:13px}.receipt-table td{color:#183b4b;font-weight:600;overflow-wrap:anywhere}.receipt-status{display:inline-block;background:#e0f5f1;color:#08645f;border-radius:30px;padding:7px 13px;font-size:13px}.receipt-foot{background:#f3f9fa;border-top:1px solid #e0ecef;padding:18px 32px;display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;color:#607b87;font-size:12px}.receipt-foot strong{color:#075575}.receipt-actions{display:flex;gap:10px;justify-content:center;margin:18px auto}.receipt-actions button{min-width:150px}
@media(max-width:560px){.receipt-top{padding:22px 18px}.receipt-body{padding:22px 18px}.receipt-brand h1{font-size:18px}.receipt-logo{width:60px;height:60px}.receipt-label strong{font-size:18px}.receipt-table th{width:38%}.receipt-foot{padding:16px 18px}}
@media print{body{background:white}.receipt-wrap{margin:0 auto;border:0;box-shadow:none;border-radius:0}.receipt-actions,header,footer,.no-print{display:none!important}main{max-width:none;margin:0;padding:0}.receipt-top{-webkit-print-color-adjust:exact;print-color-adjust:exact}.receipt-code,.receipt-status,.receipt-foot{-webkit-print-color-adjust:exact;print-color-adjust:exact}}
</style></head><body><header><a class=brand href='/'>🐬 DOLPHIN DELIVERY</a><nav class=nav><a href='/'>Home</a><a href='/track'>Track</a>{% if current_user.is_authenticated %}<a href='/admin'>Dashboard</a><a href='/logout'>Logout</a>{% else %}<a href='/login'>Admin</a>{% endif %}</nav></header><main>{% for m in get_flashed_messages() %}<p class=flash>{{m}}</p>{% endfor %}{{body|safe}}</main><footer>Dolphin Delivery · <a href='mailto:gabrielacamila6020@gmail.com'>gabrielacamila6020@gmail.com</a></footer></body></html>"""
def page(title,body,**kw):
 description=kw.pop("description","Dolphin Delivery online parcel tracking. Enter your tracking number to view recorded shipment updates and delivery progress.")
 robots=kw.pop("robots","index,follow")
 return render_template_string(BASE,title=title,description=description,robots=robots,body=render_template_string(body,**kw),**kw)
@app.route("/google8a4af3f59aa20e8e.html")
def google_site_verification():
 return "google-site-verification: google8a4af3f59aa20e8e.html\n", 200, {"Content-Type":"text/plain; charset=utf-8"}

@app.route("/healthz")
def healthz():
 try:
  db.session.execute(text("SELECT 1"))
  return jsonify({"status":"ok","database":"connected","service":"Dolphin Delivery"}),200
 except Exception:
  app.logger.exception("Database health check failed")
  return jsonify({"status":"error","database":"unavailable"}),503

@app.route("/robots.txt")
def robots():
 return "User-agent: *\nAllow: /\nDisallow: /admin\nDisallow: /login\nDisallow: /logout\nDisallow: /receipt/\nSitemap: https://dolphin-delivery.onrender.com/sitemap.xml\n", 200, {"Content-Type":"text/plain; charset=utf-8"}
@app.route("/sitemap.xml")
def sitemap():
 xml='''<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://dolphin-delivery.onrender.com/</loc></url>
  <url><loc>https://dolphin-delivery.onrender.com/track</loc></url>
</urlset>'''
 return xml, 200, {"Content-Type":"application/xml; charset=utf-8"}
@app.route("/")
def home(): return page("Online Parcel Tracking","""<section class=panel><p>YOUR PARCEL. OUR PROMISE.</p><h1>Dolphin Delivery — Online Parcel Tracking</h1><p>Track a shipment with your Dolphin Delivery tracking number. View the latest recorded shipment status and available delivery-progress updates in one place.</p><form action=/track><label for=code>Enter your tracking number</label><input id=code name=code placeholder='Example: DOLXXXXXXXXXX' required><button>Track my parcel</button></form></section><section class=card><h2>Track shipment progress</h2><p>Use the tracking number provided with your shipment receipt to look up its recorded status. Shipment history is updated when a shipment event is entered and confirmed.</p><p><a href=/track>Open the Dolphin Delivery tracking page</a></p></section><div class=grid><div class=card><h2>Shipment status updates</h2><p>Review recorded parcel milestones, including transit, customs clearance, arrival at the destination facility and delivery confirmation when available.</p></div><div class=card><h2>Shipment receipts</h2><p>Use your shipment receipt to keep your tracking number and shipment details available.</p></div></div>""",description="Track a Dolphin Delivery parcel online. Enter your shipment tracking number to view recorded status updates, shipment progress and delivery confirmation when available.")
@app.route("/track")
def track():
 c=request.args.get("code","").strip().upper()
 if not c: return page("Track a Parcel","<section class=panel><h1>Track a Dolphin Delivery parcel</h1><p>Enter the tracking number from your shipment receipt to view recorded shipment updates.</p><form><label for=code>Tracking number</label><input id=code name=code required placeholder='DOLXXXXXXXXXX'><button>Track shipment</button></form></section>",description="Dolphin Delivery parcel tracking page. Enter your tracking number to look up recorded shipment status and delivery progress.")
 s=Shipment.query.filter_by(code=c).first()
 if not s: return page("Tracking Number Not Found","<section class=panel><h1>Tracking number not found</h1><p>Check the number on your shipment receipt and try again.</p><a href=/track>Try tracking again</a></section>",robots="noindex,nofollow"),404
 return page("Shipment Tracking Details","""<section class=panel><small>TRACKING NUMBER</small><h1>{{s.code}}</h1><span class=pill>{{s.status}}</span><div class=grid><p><b>Origin</b><br>{{s.origin}}</p><p><b>Destination</b><br>{{s.destination}}</p><p><b>Recipient</b><br>{{s.recipient}}</p></div><div class=route-note><b>Estimated delivery window: up to 40 hours</b><p>This is a planning estimate, not a guaranteed delivery time. The verified shipment history below changes only when an actual scan or confirmed update is recorded.</p><b>Customs allowance: up to 8 hours</b><p>Customs timing depends on local authorities, inspections and documents. Clearance appears as complete only after confirmation.</p></div><h3>Delivery journey · estimated stages</h3><div class=route><div class=route-step><span class=route-dot>1</span><b>Shipment received</b><small>Registration and parcel check</small></div><div class=route-step><span class=route-dot>2</span><b>In transit</b><small>Main journey · estimated hours 0–24</small></div><div class=route-step><span class=route-dot>3</span><b>Customs clearance</b><small>Customs review · up to 8 hours</small></div><div class=route-step><span class=route-dot>4</span><b>Destination facility</b><small>Sorting and handover · estimated hours 32–36</small></div><div class=route-step><span class=route-dot>5</span><b>Out for delivery</b><small>Local courier route · estimated hours 36–40</small></div><div class=route-step><span class=route-dot>6</span><b>Delivered / received</b><small>Completed only after recipient handover is confirmed</small></div></div><h3>Recorded shipment history</h3>{% for e in s.events %}<div class=event><b>{{e.status}}</b><br><small>{{e.created.strftime('%d %b %Y %H:%M UTC')}}</small><p>{{e.note}}</p></div>{% endfor %}<a class='btn no-print' href='/receipt/{{s.code}}'>Receipt</a></section>""",s=s,robots="noindex,nofollow",description="Private shipment status lookup on Dolphin Delivery.")
@app.route("/receipt/<c>")
def receipt(c):
 s=Shipment.query.filter_by(code=c.upper()).first_or_404()
 return page("Shipment receipt","""<article class=receipt-wrap>
 <div class=receipt-top>
  <div class=receipt-brand>
   <svg class=receipt-logo viewBox="0 0 100 100" role=img aria-label="Dolphin Delivery logo">
    <circle cx=50 cy=50 r=48 fill="#ffffff" opacity=".13"/>
    <path d="M15 68 Q31 60 47 68 T82 68" fill="none" stroke="#8de8ee" stroke-width="4" stroke-linecap="round"/>
    <path d="M20 78 Q36 70 52 78 T84 78" fill="none" stroke="#38c5d2" stroke-width="3" stroke-linecap="round"/>
    <path d="M22 47 Q31 29 52 31 Q64 32 70 43 L84 48 L69 52 Q64 67 48 68 Q36 68 29 59 L17 60 L25 52 Z" fill="#fff"/>
    <path d="M46 33 Q43 23 51 17 Q57 28 56 33" fill="#8de8ee"/>
    <path d="M37 62 Q31 72 23 72 Q28 62 29 57" fill="#8de8ee"/>
    <circle cx=62 cy=42 r=2.2 fill="#06334b"/>
   </svg>
   <div><h1>DOLPHIN DELIVERY</h1><p>YOUR PARCEL. OUR PROMISE.</p></div>
  </div>
  <div class=receipt-label>SHIPMENT DOCUMENT<strong>RECEIPT</strong></div>
 </div>
 <div class=receipt-body>
  <div class=receipt-code><small>TRACKING NUMBER</small><strong>{{s.code}}</strong></div>
  <div class=receipt-section-title>SHIPMENT DETAILS</div>
  <table class=receipt-table>{% for k,v in [('Sender',s.sender),('Recipient',s.recipient),('Origin',s.origin),('Destination',s.destination),('Package description',s.description or 'Not specified'),('Shipping fee',s.fee or 'To be confirmed')] %}<tr><th>{{k}}</th><td>{{v}}</td></tr>{% endfor %}</table>
  <div class=receipt-section-title>DELIVERY STATUS</div>
  <span class=receipt-status>{{s.status}}</span>
  <div class=receipt-section-title>RECEIPT INFORMATION</div>
  <table class=receipt-table><tr><th>Receipt date</th><td>{{s.created.strftime('%d %B %Y, %H:%M UTC')}}</td></tr><tr><th>Document reference</th><td>{{s.code}}</td></tr></table>
 </div>
 <div class=receipt-foot><span><strong>DOLPHIN DELIVERY</strong><br>Shipment record — retain for your reference.</span><span><strong>Company location reference</strong><br>Ness County, Kansas, United States<br>38.61393, -99.62701<br><small>Geographic location only — not a mailing address.</small></span><span>gabrielacamila6020@gmail.com</span></div>
 </article>
 <div class=receipt-actions no-print><button onclick='window.print()'>Print / Save PDF</button><a class=btn href='/track?code={{s.code}}'>Track shipment</a></div>""",s=s,robots="noindex,nofollow",description="Dolphin Delivery shipment receipt.")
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
@app.route("/admin/export")
@login_required
def export_shipments():
 data=[]
 for s in Shipment.query.order_by(Shipment.id).all():
  data.append({"id":s.id,"code":s.code,"sender":s.sender,"recipient":s.recipient,"origin":s.origin,"destination":s.destination,"description":s.description,"fee":s.fee,"status":s.status,"created":s.created.isoformat() if s.created else None,"events":[{"id":e.id,"status":e.status,"note":e.note,"created":e.created.isoformat() if e.created else None} for e in s.events]})
 response=jsonify({"format":"dolphin-delivery-backup-v1","exported_at":datetime.now(timezone.utc).isoformat(),"shipments":data})
 response.headers["Content-Disposition"]="attachment; filename=dolphin-shipments-backup.json"
 return response

@app.route("/admin")
@login_required
def admin():
 rows=Shipment.query.order_by(Shipment.created.desc()).all()
 return page("Dashboard","""<section class=panel><h1>Operations dashboard</h1><a class=btn href=/admin/new>Create shipment</a> <a class=btn href=/admin/export>Download data backup</a>{% for s in rows %}<div class=card><b>{{s.code}}</b> · {{s.recipient}} · <span class=pill>{{s.status}}</span><p>{{s.origin}} → {{s.destination}}</p><a href='/receipt/{{s.code}}'>Receipt</a> · <a href='/admin/update/{{s.id}}'>Update status</a></div>{% else %}<p>No shipments created yet.</p>{% endfor %}</section>""",rows=rows)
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
 return page("Update status","""<section class=panel><h1>Update {{s.code}}</h1><form method=post><label>Status</label><select name=status>{% for x in ['Shipment received','Processing','In transit','Arrived at customs','Customs clearance in progress','Cleared by customs','Arrived at destination facility','Out for delivery','Delivered / received','Delivery exception'] %}<option>{{x}}</option>{% endfor %}</select><label>Note</label><textarea name=note></textarea><button>Save update</button></form></section>""",s=s)
with app.app_context(): db.create_all()
if __name__=="__main__": app.run(host="0.0.0.0",port=int(os.getenv("PORT",5000)))
