"""Local MongoDB initialization and administrator bootstrapping."""
import argparse
from .db import initialize
from . import models as m

def main():
    parser=argparse.ArgumentParser();parser.add_argument('command',choices=['init-db','promote-admin']);parser.add_argument('email',nargs='?');args=parser.parse_args();db=initialize()
    if args.command=='init-db':print('MongoDB collections and indexes initialized.');return
    if not args.email:parser.error('Email is required.')
    user=db.users.find_one({'email':args.email.lower()})
    if not user:parser.error('Register this email in the application first.')
    db.users.update_one({'_id':user['id']},{'$set':{'role':'admin'}})
    db.audit_events.insert_one(m.entity(actor_id=user['id'],event_type='operator.promote_admin',resource_id=user['id']));print('Administrator role assigned to the registered account.')

if __name__=='__main__':main()
