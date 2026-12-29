
from flask_wtf import FlaskForm
from wtforms import (
    StringField,
    PasswordField,
    SubmitField,
    TextAreaField,
    SelectField,
    DateField
)
from wtforms.validators import (
    DataRequired,
    Email,
    EqualTo,
    Length,
    Optional
)
from wtforms.fields import SelectChoice


class RegistrationForm(FlaskForm):
    username = StringField(
        "Username",
        validators=[
            DataRequired(),
            Length(min=3, max=80)
        ]
    )

    email = StringField(
        "Email",
        validators=[
            DataRequired(),
            Email(),
            Length(max=120)
        ]
    )

    password = PasswordField(
        "Password",
        validators=[
            DataRequired(),
            Length(min=12, max=128)
        ]
    )

    confirm_password = PasswordField(
        "Confirm Password",
        validators=[
            DataRequired(),
            EqualTo("password", message="Passwords must match.")
        ]
    )

    submit = SubmitField("Register")


class LoginForm(FlaskForm):
    username = StringField(
        "Username",
        validators=[DataRequired()]
    )

    password = PasswordField(
        "Password",
        validators=[DataRequired()]
    )

    submit = SubmitField("Login")


class ProjectForm(FlaskForm):
    name = StringField(
        "Project Name",
        validators=[
            DataRequired(),
            Length(min=3, max=120)
        ]
    )

    description = TextAreaField(
        "Description",
        validators=[
            Optional(),
            Length(max=5000)
        ]
    )

    submit = SubmitField("Save Project")


class TaskForm(FlaskForm):
    title = StringField(
        "Task Title",
        validators=[
            DataRequired(),
            Length(min=3, max=150)
        ]
    )

    description = TextAreaField(
        "Description",
        validators=[
            Optional(),
            Length(max=5000)
        ]
    )

    status = SelectField(
        "Status",
        choices=[
           SelectChoice("todo", "To Do"),
           SelectChoice("in_progress", "In Progress"),
           SelectChoice("done", "Done")
        ],
        default="todo",
        validators=[DataRequired()]
    )

    due_date = DateField(
        "Due Date",
        format="%Y-%m-%d",
        validators=[Optional()]
    )

    submit = SubmitField("Save Task")
