{{/*
Expand the name of the chart.
*/}}
{{- define "creatorvault-backend.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Create a default fully qualified app name.
We truncate at 63 chars because some Kubernetes name fields are limited to this (by the DNS naming spec).
If release name contains chart name it will be used as a full name.
*/}}
{{- define "creatorvault-backend.fullname" -}}
{{- if .Values.fullnameOverride }}
{{- .Values.fullnameOverride | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- $name := default .Chart.Name .Values.nameOverride }}
{{- if contains $name .Release.Name }}
{{- .Release.Name | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- printf "%s-%s" .Release.Name $name | trunc 63 | trimSuffix "-" }}
{{- end }}
{{- end }}
{{- end }}

{{/*
Create chart name and version as used by the chart label.
*/}}
{{- define "creatorvault-backend.chart" -}}
{{- printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Common labels
*/}}
{{- define "creatorvault-backend.labels" -}}
helm.sh/chart: {{ include "creatorvault-backend.chart" . }}
{{ include "creatorvault-backend.selectorLabels" . }}
{{- if .Chart.AppVersion }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
{{- end }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
app.kubernetes.io/part-of: creatorvault
app.kubernetes.io/component: backend
{{- end }}

{{/*
Selector labels
*/}}
{{- define "creatorvault-backend.selectorLabels" -}}
app.kubernetes.io/name: {{ include "creatorvault-backend.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}

{{/*
Create the name of the service account to use
*/}}
{{- define "creatorvault-backend.serviceAccountName" -}}
{{- if .Values.serviceAccount.create }}
{{- default (include "creatorvault-backend.fullname" .) .Values.serviceAccount.name }}
{{- else }}
{{- default "default" .Values.serviceAccount.name }}
{{- end }}
{{- end }}

{{/*
Create the image name with tag
*/}}
{{- define "creatorvault-backend.image" -}}
{{- $tag := .Values.image.tag | default .Chart.AppVersion }}
{{- printf "%s:%s" .Values.image.repository $tag }}
{{- end }}

{{/*
Create the migration image name with tag
*/}}
{{- define "creatorvault-backend.migrationImage" -}}
{{- $tag := .Values.migration.image.tag | default .Values.image.tag | default .Chart.AppVersion }}
{{- printf "%s:%s" .Values.migration.image.repository $tag }}
{{- end }}

{{/*
Create the ConfigMap name
*/}}
{{- define "creatorvault-backend.configMapName" -}}
{{- printf "%s-config" (include "creatorvault-backend.fullname" .) }}
{{- end }}

{{/*
Create the Secret name
*/}}
{{- define "creatorvault-backend.secretName" -}}
{{- printf "%s-secret" (include "creatorvault-backend.fullname" .) }}
{{- end }}

{{/*
Create environment variables from values
*/}}
{{- define "creatorvault-backend.env" -}}
{{- range $key, $value := .Values.env }}
- name: {{ $key }}
  value: {{ $value | quote }}
{{- end }}
{{- end }}

{{/*
Create database URL from components
*/}}
{{- define "creatorvault-backend.databaseUrl" -}}
{{- printf "postgresql+asyncpg://%s:$(DATABASE_PASSWORD)@%s:%s/%s?ssl=%s" .Values.database.user .Values.database.host .Values.database.port .Values.database.name .Values.database.sslMode }}
{{- end }}
