from src.models.database import db, BaseModel
from datetime import datetime
import json

class Workflow(BaseModel):
    __tablename__ = 'workflows'
    
    # Basic Information
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    category = db.Column(db.String(50))  # automation, data_processing, content_creation, etc.
    
    # Owner Information
    owner_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False)
    
    # Workflow Configuration
    workflow_data = db.Column(db.Text)  # JSON representation of the workflow
    trigger_type = db.Column(db.String(50))  # manual, scheduled, webhook, event
    trigger_config = db.Column(db.Text)  # JSON configuration for triggers
    
    # Status and Execution
    is_active = db.Column(db.Boolean, default=True)
    is_public = db.Column(db.Boolean, default=False)
    status = db.Column(db.String(20), default='draft')  # draft, active, paused, error
    
    # Execution Statistics
    execution_count = db.Column(db.Integer, default=0)
    success_count = db.Column(db.Integer, default=0)
    error_count = db.Column(db.Integer, default=0)
    last_execution = db.Column(db.DateTime)
    last_execution_status = db.Column(db.String(20))  # success, error, running
    last_execution_duration = db.Column(db.Float)  # in seconds
    
    # Scheduling
    schedule_enabled = db.Column(db.Boolean, default=False)
    schedule_cron = db.Column(db.String(100))  # cron expression
    next_run = db.Column(db.DateTime)
    
    # Versioning
    version = db.Column(db.String(20), default='1.0.0')
    
    # Relationships
    owner = db.relationship('User', backref='workflows')
    executions = db.relationship('WorkflowExecution', backref='workflow', lazy='dynamic', cascade='all, delete-orphan')
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.workflow_data:
            self.workflow_data = json.dumps({
                'nodes': [],
                'connections': [],
                'variables': {}
            })
        if not self.trigger_config:
            self.trigger_config = json.dumps({})
    
    def get_workflow_data(self):
        """Get workflow data as dict"""
        try:
            return json.loads(self.workflow_data) if self.workflow_data else {}
        except:
            return {}
    
    def set_workflow_data(self, data_dict):
        """Set workflow data from dict"""
        self.workflow_data = json.dumps(data_dict)
    
    def get_trigger_config(self):
        """Get trigger configuration as dict"""
        try:
            return json.loads(self.trigger_config) if self.trigger_config else {}
        except:
            return {}
    
    def set_trigger_config(self, config_dict):
        """Set trigger configuration from dict"""
        self.trigger_config = json.dumps(config_dict)
    
    def get_nodes(self):
        """Get workflow nodes"""
        data = self.get_workflow_data()
        return data.get('nodes', [])
    
    def get_connections(self):
        """Get workflow connections"""
        data = self.get_workflow_data()
        return data.get('connections', [])
    
    def get_variables(self):
        """Get workflow variables"""
        data = self.get_workflow_data()
        return data.get('variables', {})
    
    def add_node(self, node_data):
        """Add a node to the workflow"""
        data = self.get_workflow_data()
        if 'nodes' not in data:
            data['nodes'] = []
        data['nodes'].append(node_data)
        self.set_workflow_data(data)
    
    def add_connection(self, connection_data):
        """Add a connection between nodes"""
        data = self.get_workflow_data()
        if 'connections' not in data:
            data['connections'] = []
        data['connections'].append(connection_data)
        self.set_workflow_data(data)
    
    def set_variable(self, key, value):
        """Set a workflow variable"""
        data = self.get_workflow_data()
        if 'variables' not in data:
            data['variables'] = {}
        data['variables'][key] = value
        self.set_workflow_data(data)
    
    def validate_workflow(self):
        """Validate workflow structure"""
        data = self.get_workflow_data()
        nodes = data.get('nodes', [])
        connections = data.get('connections', [])
        
        # Check if workflow has nodes
        if not nodes:
            return False, "Workflow must have at least one node"
        
        # Check if all connections reference valid nodes
        node_ids = {node.get('id') for node in nodes}
        for conn in connections:
            if conn.get('source') not in node_ids or conn.get('target') not in node_ids:
                return False, "Invalid connection references"
        
        return True, "Workflow is valid"
    
    def can_execute(self):
        """Check if workflow can be executed"""
        if not self.is_active:
            return False, "Workflow is not active"
        
        is_valid, message = self.validate_workflow()
        if not is_valid:
            return False, message
        
        return True, "Workflow can be executed"
    
    def record_execution(self, status, duration=None, error_message=None, output_data=None):
        """Record workflow execution"""
        self.execution_count += 1
        self.last_execution = datetime.utcnow()
        self.last_execution_status = status
        
        if duration:
            self.last_execution_duration = duration
        
        if status == 'success':
            self.success_count += 1
        elif status == 'error':
            self.error_count += 1
        
        # Create execution record
        execution = WorkflowExecution(
            workflow_id=self.id,
            status=status,
            duration=duration,
            error_message=error_message,
            output_data=json.dumps(output_data) if output_data else None
        )
        db.session.add(execution)
        db.session.commit()
    
    def get_success_rate(self):
        """Calculate success rate percentage"""
        if self.execution_count == 0:
            return 0
        return (self.success_count / self.execution_count) * 100
    
    def to_dict(self, include_data=False):
        """Convert workflow to dictionary"""
        data = super().to_dict()
        
        # Add computed fields
        data['success_rate'] = self.get_success_rate()
        data['can_execute'], data['execution_message'] = self.can_execute()
        
        # Add owner information
        if hasattr(self, 'owner') and self.owner:
            data['owner'] = {
                'id': self.owner.id,
                'username': self.owner.username,
                'display_name': self.owner.display_name
            }
        
        # Include workflow data only if requested
        if include_data:
            data['workflow_data'] = self.get_workflow_data()
            data['trigger_config'] = self.get_trigger_config()
        
        return data
    
    def __repr__(self):
        return f'<Workflow {self.name}>'


class WorkflowExecution(BaseModel):
    __tablename__ = 'workflow_executions'
    
    # Execution Information
    workflow_id = db.Column(db.String(36), db.ForeignKey('workflows.id'), nullable=False)
    status = db.Column(db.String(20), nullable=False)  # success, error, running, cancelled
    duration = db.Column(db.Float)  # execution time in seconds
    
    # Execution Data
    input_data = db.Column(db.Text)  # JSON input data
    output_data = db.Column(db.Text)  # JSON output data
    error_message = db.Column(db.Text)
    
    # Execution Context
    triggered_by = db.Column(db.String(50))  # manual, schedule, webhook, etc.
    execution_context = db.Column(db.Text)  # JSON context data
    
    def get_input_data(self):
        """Get input data as dict"""
        try:
            return json.loads(self.input_data) if self.input_data else {}
        except:
            return {}
    
    def set_input_data(self, data_dict):
        """Set input data from dict"""
        self.input_data = json.dumps(data_dict)
    
    def get_output_data(self):
        """Get output data as dict"""
        try:
            return json.loads(self.output_data) if self.output_data else {}
        except:
            return {}
    
    def set_output_data(self, data_dict):
        """Set output data from dict"""
        self.output_data = json.dumps(data_dict)
    
    def get_execution_context(self):
        """Get execution context as dict"""
        try:
            return json.loads(self.execution_context) if self.execution_context else {}
        except:
            return {}
    
    def set_execution_context(self, context_dict):
        """Set execution context from dict"""
        self.execution_context = json.dumps(context_dict)
    
    def to_dict(self):
        """Convert execution to dictionary"""
        data = super().to_dict()
        data['input_data'] = self.get_input_data()
        data['output_data'] = self.get_output_data()
        data['execution_context'] = self.get_execution_context()
        return data
    
    def __repr__(self):
        return f'<WorkflowExecution {self.id}>'

