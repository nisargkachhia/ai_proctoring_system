from django.contrib.auth import get_user_model
from rest_framework import viewsets, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, AllowAny, BasePermission
from rest_framework.decorators import action

from .models import Exam, ExamSession, ProctorEvent
from .serializers import (
    UserSerializer,
    RegisterSerializer,
    ExamSerializer,
    ExamSessionSerializer,
    ProctorEventSerializer,
)
from .detection import analyze_frame

User = get_user_model()


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class CurrentUserView(APIView):
    def get(self, request):
        return Response(UserSerializer(request.user).data)


class ExamViewSet(viewsets.ModelViewSet):
    serializer_class = ExamSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if self.request.user.is_instructor:
            return Exam.objects.filter(created_by=self.request.user)
        return Exam.objects.all()

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

class IsInstructor(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_instructor


class ExamSessionViewSet(viewsets.ModelViewSet):
    serializer_class = ExamSessionSerializer
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        if self.action in ["create", "update", "partial_update", "destroy"]:
            return [IsInstructor()]
        return [IsAuthenticated()]
    
    def get_queryset(self):
        user = self.request.user
        if user.is_instructor:
            return ExamSession.objects.all()  # instructor can view all sessions
        return ExamSession.objects.filter(student=user)

    def get_queryset(self):
        if self.request.user.is_instructor:
            return ExamSession.objects.filter(exam__created_by=self.request.user)
        return ExamSession.objects.filter(student=self.request.user)

    @action(detail=False, methods=['post'])
    def start_session(self, request):
        exam_id = request.data.get('exam_id')
        try:
            exam = Exam.objects.get(id=exam_id)
        except Exam.DoesNotExist:
            return Response({'detail': 'Exam not found'}, status=404)

        session = ExamSession.objects.create(student=request.user, exam=exam)
        return Response(ExamSessionSerializer(session).data)

    @action(detail=True, methods=['post'])
    def end_session(self, request, pk=None):
        try:
            session = ExamSession.objects.get(pk=pk, student=request.user)
        except ExamSession.DoesNotExist:
            return Response({'detail': 'Session not found'}, status=404)
        session.status = 'completed'
        session.save()
        return Response(ExamSessionSerializer(session).data)


class FrameAnalysisView(APIView):
    """
    Receives webcam frame (base64), analyzes it,
    creates ProctorEvent if needed, and returns flags.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        frame_data = request.data.get('frame')
        session_id = request.data.get('session_id')

        if not frame_data or not session_id:
            return Response({'detail': 'frame and session_id required'}, status=400)

        try:
            session = ExamSession.objects.get(id=session_id, student=request.user)
        except ExamSession.DoesNotExist:
            return Response({'detail': 'Invalid session'}, status=404)

        flags = analyze_frame(frame_data)

        events_created = []
        if flags['face_missing']:
            events_created.append(
                ProctorEvent.objects.create(
                    session=session,
                    event_type='FACE_MISSING',
                    confidence=0.9,
                    details='No face detected in frame',
                )
            )
        if flags['multiple_persons']:
            events_created.append(
                ProctorEvent.objects.create(
                    session=session,
                    event_type='MULTIPLE_PERSONS',
                    confidence=0.9,
                    details='More than one face detected',
                )
            )
        if flags['phone_detected']:
            events_created.append(
                ProctorEvent.objects.create(
                    session=session,
                    event_type='PHONE_DETECTED',
                    confidence=0.9,
                    details='Phone detected in frame',
                )
            )

        events_serialized = ProctorEventSerializer(events_created, many=True).data

        return Response({
            'flags': flags,
            'new_events': events_serialized,
        })
