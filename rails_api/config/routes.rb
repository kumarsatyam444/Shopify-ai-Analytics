# frozen_string_literal: true

Rails.application.routes.draw do
  namespace :api do
    namespace :v1 do
      # OAuth flow
      get 'oauth/authorize', to: 'oauth#authorize', as: 'oauth_authorize'
      get 'oauth/callback', to: 'oauth#callback', as: 'oauth_callback'

      # Analytics questions
      post 'questions', to: 'questions#create'

      # Health check
      get 'health', to: 'health#check'
    end
  end

  # Root path
  root 'api/v1/health#check'
end
