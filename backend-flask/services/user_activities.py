from datetime import datetime, timedelta, timezone

from aws_xray_sdk.core import xray_recorder


class UserActivities:

    def run(user_handle):
        with xray_recorder.in_subsegment('user-activities') as subsegment:

            model = {
                'errors': None,
                'data': None
            }

            now = datetime.now(timezone.utc).astimezone()
            
            if user_handle is None or len(user_handle) < 1:
                model['errors'] = ['blank_user_handle']
                _dict = {
                    'now': now.isoformat(),
                    'results-size': 0,
                    'user_handle': user_handle
                }
            else:
                now = datetime.now()
                results = [{
                    'uuid': '248959df-3079-4947-b847-9e0892d1bab4',
                    'handle': 'Andrew Brown',
                    'message': 'Cloud is fun!',
                    'created_at': (now - timedelta(days=1)).isoformat(),
                    'expires_at': (now + timedelta(days=31)).isoformat()
                }]
                model['data'] = results
                _dict = {
                    'now': now.isoformat(),
                    'results-size': len(results),
                    'user_handle': user_handle
                }
            
            subsegment.put_metadata('key', _dict, 'user-activities')
            return model
