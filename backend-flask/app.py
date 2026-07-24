from flask import Flask
from flask import request
from flask_cors import CORS, cross_origin
import os

from services.home_activities import *
from services.user_activities import *
from services.create_activity import *
from services.create_reply import *
from services.search_activities import *
from services.message_groups import *
from services.messages import *
from services.create_message import *
from services.notifications_activities import *

from opentelemetry import trace
from opentelemetry.instrumentation.flask import FlaskInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

# AWS X-RAY
from aws_xray_sdk.core import xray_recorder
from aws_xray_sdk.ext.flask.middleware import XRayMiddleware

# AWS Logs
import watchtower
import logging
import boto3
from time import strftime

# Rollbar
import os

try:
    import rollbar
    import rollbar.contrib.flask

    ROLLBAR_AVAILABLE = True
except Exception:
    # Provide a no-op fallback when rollbar is not installed (useful for local/dev)
    from types import SimpleNamespace


    class _RollbarNoop:
        def init(self, *args, **kwargs):
            return None

        def report_message(self, *args, **kwargs):
            return None

        def report_exc_info(self, *args, **kwargs):
            return None


    class _ContribFlaskNoop:
        @staticmethod
        def report_exception(*args, **kwargs):
            return None


    rollbar = _RollbarNoop()
    rollbar.contrib = SimpleNamespace(flask=_ContribFlaskNoop())
    ROLLBAR_AVAILABLE = False

from flask import got_request_exception

# Ensure boto3 has a region: prefer AWS_REGION, then AWS_DEFAULT_REGION, then fallback
aws_region = os.getenv("AWS_REGION") or os.getenv("AWS_DEFAULT_REGION") or "us-east-1"
_boto3_session = boto3.Session(region_name=aws_region)
# Create a logs client from the session and pass it to watchtower
_boto3_logs_client = _boto3_session.client('logs')

# Configuring Logger to Use CloudWatch
LOGGER = logging.getLogger(__name__)
LOGGER.setLevel(logging.DEBUG)
console_handler = logging.StreamHandler()
LOGGER.addHandler(console_handler)

# Try to attach CloudWatch handler but don't let missing/invalid AWS credentials break imports
try:
    cw_handler = watchtower.CloudWatchLogHandler(log_group='cruddur', boto3_client=_boto3_logs_client)
    LOGGER.addHandler(cw_handler)
    LOGGER.info(f"Logger initialized for AWS region: {aws_region}")
except Exception as e:
    # Keep running without CloudWatch logging in local/dev environments
    LOGGER.warning(f"CloudWatchLogHandler unavailable, continuing without it: {e}")

# HoneyComb ---------
# Initialize tracing and an exporter that can send data to Honeycomb
provider = TracerProvider()
processor = BatchSpanProcessor(OTLPSpanExporter())
provider.add_span_processor(processor)
trace.set_tracer_provider(provider)
tracer = trace.get_tracer(__name__)

app = Flask(__name__)
frontend = os.getenv('FRONTEND_URL')
backend = os.getenv('BACKEND_URL')
origins = [frontend, backend]
cors = CORS(
    app,
    resources={r"/api/*": {"origins": origins}},
    expose_headers="location,link",
    allow_headers="content-type,if-modified-since",
    methods="OPTIONS,GET,HEAD,POST"
)
# Initialize automatic instrumentation with Flask
FlaskInstrumentor().instrument_app(app)
RequestsInstrumentor().instrument()

xray_url = os.getenv("AWS_XRAY_URL", "http://localhost:2000")
if xray_url:
    xray_recorder.configure(service='backend-flask', daemon_address=xray_url.replace('http://', ''))
    XRayMiddleware(app, xray_recorder)

# Initialize Rollbar
rollbar_access_token = os.getenv('ROLLBAR_ACCESS_TOKEN')

with app.app_context():
    """init rollbar module"""
    rollbar.init(
        # access token
        '83fb6563e1d642b48ddf3b72031def5c',
        # environment name - any string, like 'production' or 'development'
        'flasktest',
        # server root directory, makes tracebacks prettier
        root=os.path.dirname(os.path.realpath(__file__)),
        # flask already sets up logging
        allow_logging_basic_config=False)

    # send exceptions from `app` to rollbar, using flask's signal system.
    got_request_exception.connect(rollbar.contrib.flask.report_exception, app)


@app.route('/rollbar/test-2', methods=['GET'])
def hello():
    print("DEBUG - in hello()")
    x = None
    x[5]
    return "Hello World!"


@app.route('/rollbar/test', methods=['GET'])
def rollbar_test():
    rollbar.report_message('Hello World!', 'warning')
    return "Hello World!"


@app.after_request
def after_request(response):
    timestamp = strftime('[%Y-%b-%d %H:%M]')
    LOGGER.error('%s %s %s %s %s %s', timestamp, request.remote_addr, request.method, request.scheme, request.full_path,
                 response.status)
    return response


@app.route("/api/message_groups", methods=['GET'])
def data_message_groups():
    user_handle = 'andrewbrown'
    model = MessageGroups.run(user_handle=user_handle)
    if model['errors'] is not None:
        return model['errors'], 422
    else:
        return model['data'], 200


@app.route("/api/messages/@<string:handle>", methods=['GET'])
def data_messages(handle):
    user_sender_handle = 'andrewbrown'
    user_receiver_handle = request.args.get('user_reciever_handle')

    model = Messages.run(user_sender_handle=user_sender_handle, user_receiver_handle=user_receiver_handle)
    if model['errors'] is not None:
        return model['errors'], 422
    else:
        return model['data'], 200
    return


@app.route("/api/messages", methods=['POST', 'OPTIONS'])
@cross_origin()
def data_create_message():
    user_sender_handle = 'andrewbrown'
    user_receiver_handle = request.json['user_receiver_handle']
    message = request.json['message']

    model = CreateMessage.run(message=message, user_sender_handle=user_sender_handle,
                              user_receiver_handle=user_receiver_handle)
    if model['errors'] is not None:
        return model['errors'], 422
    else:
        return model['data'], 200
    return


@app.route("/api/activities/home", methods=['GET'])
@xray_recorder.capture('activities_home')
def data_home():
    data = HomeActivities.run(logger=LOGGER)
    return data, 200


@app.route("/api/activities/notifications", methods=['GET'])
def data_notifications():
    data = NotificationsActivities.run()
    return data, 200


@app.route("/api/activities/@<string:handle>", methods=['GET'])
@xray_recorder.capture('activities')
def data_handle(handle):
    model = UserActivities.run(handle)
    if model['errors'] is not None:
        return model['errors'], 422
    else:
        return model['data'], 200


@app.route("/api/activities/search", methods=['GET'])
def data_search():
    term = request.args.get('term')
    model = SearchActivities.run(term)
    if model['errors'] is not None:
        return model['errors'], 422
    else:
        return model['data'], 200
    return


@app.route("/api/activities", methods=['POST', 'OPTIONS'])
@cross_origin()
def data_activities():
    user_handle = 'andrewbrown'
    message = request.json['message']
    ttl = request.json['ttl']
    model = CreateActivity.run(message, user_handle, ttl)
    if model['errors'] is not None:
        return model['errors'], 422
    else:
        return model['data'], 200
    return


@app.route("/api/activities/<string:activity_uuid>", methods=['GET'])
@xray_recorder.capture('activities_show')
def data_show_activity(activity_uuid):
    data = ShowActivities.run(activity_uuid=activity_uuid)
    return data, 200


@app.route("/api/activities/<string:activity_uuid>/reply", methods=['POST', 'OPTIONS'])
@cross_origin()
def data_activities_reply(activity_uuid):
    user_handle = 'andrewbrown'
    message = request.json['message']
    model = CreateReply.run(message, user_handle, activity_uuid)
    if model['errors'] is not None:
        return model['errors'], 422
    else:
        return model['data'], 200
    return


if __name__ == "__main__":
    port = int(os.environ.get('PORT', 4567))
    app.run(debug=False, host='0.0.0.0', port=port)
