"""Local operator command; no default administrator credentials."""
import argparse
from sqlalchemy import select
from .db import SessionLocal
from . import models as m

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('command',choices=['promote-admin'])
    parser.add_argument('email')
    args=parser.parse_args()
    with SessionLocal() as db:
        user=db.scalar(select(m.User).where(m.User.email==args.email.lower()))
        if not user:parser.error('Register this email in the application first.')
        user.role='admin'
        db.add(m.AuditEvent(actor_id=user.id,event_type='operator.promote_admin',resource_id=user.id));db.commit()
        print('Administrator role assigned to the registered account.')

if __name__=='__main__':main()
