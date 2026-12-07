import os, io
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, abort, send_file, flash
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
app=Flask(__name__)
production=os.getenv('PRODUCTION')=='1'
app.config.update(SECRET_KEY=os.environ['SECRET_KEY'], SQLALCHEMY_DATABASE_URI=os.getenv('DATABASE_URL','sqlite:///siilva.db').replace('postgres://','postgresql+psycopg://',1).replace('postgresql://','postgresql+psycopg://',1), MAX_CONTENT_LENGTH=25*1024*1024, SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SECURE=production, SESSION_COOKIE_SAMESITE='Lax')
db=SQLAlchemy(app); CSRFProtect(app)
class User(db.Model):
 id=db.Column(db.Integer,primary_key=True)
 email=db.Column(db.String(254),unique=True,nullable=False)
 password=db.Column(db.String(255),nullable=False)
 admin=db.Column(db.Boolean,default=False)
class Application(db.Model):
 id=db.Column(db.Integer,primary_key=True)
 user_id=db.Column(db.Integer,db.ForeignKey('user.id'),nullable=False)
 company=db.Column(db.String(200),nullable=False)
 status=db.Column(db.String(50),default='Submitted')
 partner=db.Column(db.String(200),default='Not assigned')
 notes=db.Column(db.Text,default='')
 documents=db.relationship('Document',backref='application',cascade='all, delete-orphan')
class Document(db.Model):
 id=db.Column(db.Integer,primary_key=True)
 application_id=db.Column(db.Integer,db.ForeignKey('application.id'),nullable=False)
 name=db.Column(db.String(255),nullable=False)
 data=db.Column(db.LargeBinary,nullable=False)
STATUSES=['Submitted','Under review','More information required','Accepted as client','Referred to lender','Closed','Declined']
@app.context_processor
def context(): return dict(user=db.session.get(User,session.get('uid')) if session.get('uid') else None)
def protected(admin=False):
 def decorate(fn):
  @wraps(fn)
  def wrapped(*a,**kw):
   u=db.session.get(User,session.get('uid')) if session.get('uid') else None
   if not u: return redirect(url_for('login'))
   if admin and not u.admin: abort(403)
   return fn(*a,**kw)
  return wrapped
 return decorate
@app.route('/')
def home(): return render_template('home.html')
@app.route('/about')
def about(): return render_template('about.html')
@app.route('/terms')
def terms(): return render_template('terms.html')
@app.route('/register',methods=['GET','POST'])
def register():
 if request.method=='POST':
  email=request.form['email'].strip().lower(); password=request.form['password']
  if len(password)<12 or len(email)>254 or '@' not in email: flash('Use a valid email and at least 12 password characters.')
  elif User.query.filter_by(email=email).first(): flash('Account already exists.')
  else:
   db.session.add(User(email=email,password=generate_password_hash(password))); db.session.commit(); return redirect(url_for('login'))
 return render_template('auth.html',register=True)
@app.route('/login',methods=['GET','POST'])
def login():
 if request.method=='POST':
  u=User.query.filter_by(email=request.form['email'].strip().lower()).first()
  if u and check_password_hash(u.password,request.form['password']):
   session.clear(); session['uid']=u.id; return redirect(url_for('admin' if u.admin else 'profile'))
  flash('Invalid credentials.')
 return render_template('auth.html',register=False)
@app.post('/logout')
def logout(): session.clear(); return redirect(url_for('home'))
@app.route('/analyse',methods=['GET','POST'])
@protected()
def analyse():
 if request.method=='POST':
  company=request.form['company'].strip(); files=request.files.getlist('documents')
  if not company or len(company)>200 or not request.form.get('consent') or not files or len(files)>10: abort(400)
  prepared=[]
  for f in files:
   name=secure_filename(f.filename or ''); data=f.read(10*1024*1024+1)
   if not name or '.' not in name or name.rsplit('.',1)[1].lower() not in {'pdf','csv','xlsx','xls','docx','png','jpg','jpeg','txt'} or not data or len(data)>10*1024*1024: flash('Invalid file type or size (10 MB maximum per file).'); return render_template('analyse.html')
   prepared.append((name,data))
  a=Application(user_id=session['uid'],company=company); db.session.add(a); db.session.flush()
  for name,data in prepared: db.session.add(Document(application_id=a.id,name=name,data=data))
  db.session.commit(); return redirect(url_for('profile'))
 return render_template('analyse.html')
@app.route('/profile')
@protected()
def profile(): return render_template('profile.html',applications=Application.query.filter_by(user_id=session['uid']).order_by(Application.id.desc()).all())
@app.route('/admin')
@protected(True)
def admin(): return render_template('admin.html',applications=Application.query.order_by(Application.id.desc()).all(),statuses=STATUSES)
@app.post('/admin/<int:id>')
@protected(True)
def update(id):
 a=db.get_or_404(Application,id); status=request.form['status']; partner=request.form['partner'].strip(); notes=request.form['notes']
 if status not in STATUSES or len(partner)>200 or len(notes)>5000: abort(400)
 a.status=status; a.partner=partner or 'Not assigned'; a.notes=notes; db.session.commit(); return redirect(url_for('admin'))
@app.route('/document/<int:id>')
@protected()
def document(id):
 d=db.get_or_404(Document,id); u=db.session.get(User,session['uid'])
 if not u.admin and d.application.user_id!=u.id: abort(403)
 return send_file(io.BytesIO(d.data),download_name=d.name,as_attachment=True,mimetype='application/octet-stream',max_age=0)
@app.after_request
def headers(r):
 r.headers['X-Content-Type-Options']='nosniff'; r.headers['X-Frame-Options']='DENY'; r.headers['Cache-Control']='no-store'; return r
@app.cli.command('init-db')
def init_db(): db.create_all()
@app.cli.command('create-admin')
def create_admin():
 import getpass
 email=input('Admin email: ').strip().lower(); password=getpass.getpass('Password (12+ characters): ')
 if len(password)<12 or User.query.filter_by(email=email).first(): raise ValueError('Invalid password or existing account')
 db.session.add(User(email=email,password=generate_password_hash(password),admin=True)); db.session.commit()
if __name__=='__main__': app.run()
